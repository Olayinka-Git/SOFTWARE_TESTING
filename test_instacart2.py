import re
from time import monotonic, sleep
from urllib.parse import parse_qs, urlsplit

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from test_instacart import INSTACART_URL, create_chrome


WALMART_RETAILER = "walmart-canada"
SHOPPING_LIST = ("turkey", "eggs")
REMOVAL_TIMEOUT_SECONDS = 10
STEP_PAUSE_SECONDS = 3
CART_PREVIEW_SECONDS = 5
PRODUCT_LINKS = (By.CSS_SELECTOR, "a[href*='/products/']")
SEARCH_BOX = (By.CSS_SELECTOR, "input[placeholder*='Search' i], input[type='search']")
SIGN_IN_TIMEOUT_SECONDS = 180
CART_BUTTON = (By.CSS_SELECTOR, "button[aria-label^='View Cart']")
ADD_BUTTON = (
    By.XPATH,
    "//button[starts-with(normalize-space(.), 'Add to cart')"
    " or starts-with(@aria-label, 'Add to cart')]",
)
SIGN_IN_DIALOG = (By.CSS_SELECTOR, ".AuthModal__Overlay [role='dialog']")
GUEST_LOGIN_BUTTON = (By.XPATH, "//header//button[normalize-space(.)='Log in']")


def visible_button(driver, locator):
    return next(
        (button for button in driver.find_elements(*locator)
         if button.is_displayed() and button.is_enabled()),
        None,
    )


def cart_count(driver):
    button = visible_button(driver, CART_BUTTON)
    if button:
        label = button.get_attribute("aria-label") or ""
        match = re.search(r"\bItems in cart:\s*(\d+)\b", label)
        if match:
            return int(match.group(1))
    return None


def cart_with_count(driver, count):
    if cart_count(driver) == count:
        return visible_button(driver, CART_BUTTON)
    return None


def sign_in_is_visible(driver):
    return any(dialog.is_displayed() for dialog in driver.find_elements(*SIGN_IN_DIALOG))


def signed_in_store_is_visible(driver):
    return (
        visible_button(driver, CART_BUTTON) is not None
        and not sign_in_is_visible(driver)
        and not any(button.is_displayed() for button in driver.find_elements(*GUEST_LOGIN_BUTTON))
    )


def wait_for_manual_sign_in(driver):
    print("Sign in to Instacart in Chrome. The test will resume automatically.", flush=True)
    WebDriverWait(
        driver, SIGN_IN_TIMEOUT_SECONDS, ignored_exceptions=(StaleElementReferenceException,)
    ).until(signed_in_store_is_visible, "Instacart sign-in was not detected within 3 minutes.")
    print("Instacart sign-in detected. Continuing the cart test.", flush=True)


def add_product(driver, wait, product_url, previous_count):
    expected_count = previous_count + 1
    try:
        wait.until(lambda current_driver: visible_button(current_driver, ADD_BUTTON)).click()
    except ElementClickInterceptedException:
        if not sign_in_is_visible(driver):
            raise

    cart_button = wait.until(
        lambda current_driver: cart_with_count(current_driver, expected_count)
        or sign_in_is_visible(current_driver),
        f"Expected the cart count to reach {expected_count} or Instacart to request sign-in.",
    )
    if cart_button is True:
        wait_for_manual_sign_in(driver)
        if driver.current_url.split("?")[0] != product_url.split("?")[0]:
            driver.get(product_url)
        wait.until(
            lambda current_driver: cart_with_count(current_driver, expected_count)
            or cart_with_count(current_driver, previous_count),
            "Expected the cart count before or after adding the product.",
        )
        if cart_with_count(driver, previous_count):
            wait.until(lambda current_driver: visible_button(current_driver, ADD_BUTTON)).click()

    return wait.until(
        lambda current_driver: cart_with_count(current_driver, expected_count),
        f"Adding one product should increase the cart count to {expected_count}.",
    )


def cart_product(driver, product_name):
    # Inspect the cart in one browser call, even when it contains many items.
    return driver.execute_script(
        r"""
        const productName = arguments[0];
        const isRemoveButton = (button) =>
            (button.getAttribute("aria-label") || "").startsWith("Remove") ||
            button.textContent.trim() === "Remove";
        const price = /\$\s*\d+(?:,\d{3})*\.\d{2}\b/;

        for (const button of document.querySelectorAll("button")) {
            if (!isRemoveButton(button) || button.disabled ||
                !button.checkVisibility({visibilityProperty: true})) {
                continue;
            }

            for (let row = button.parentElement; row; row = row.parentElement) {
                if (row === document.body || row.getAttribute("role") === "dialog") {
                    break;
                }
                const removeButtons = [...row.querySelectorAll("button")].filter(isRemoveButton);
                if (removeButtons.length > 1) {
                    break;
                }
                const text = row.innerText;
                const lines = text.split("\n").map((line) => line.trim().replace(/\s+/g, " "));
                if (lines.some((line) => line === productName || line.startsWith(productName + " ("))) {
                    if (price.test(text)) {
                        return button;
                    }
                    break;
                }
            }
        }
        return null;
        """,
        product_name,
    )


def matching_product_urls(driver, retailer, term):
    product_name = re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)
    pet_food = re.compile(r"\b(?:cat|dog|pet|kitten|puppy)\b", re.IGNORECASE)
    matches = {}
    for link in driver.find_elements(*PRODUCT_LINKS):
        if not link.is_displayed():
            continue
        href = link.get_attribute("href") or ""
        url = urlsplit(href)
        if parse_qs(url.query).get("retailerSlug") != [retailer]:
            continue
        label = f"{link.text} {link.get_attribute('aria-label') or ''}"
        if product_name.search(label) and not pet_food.search(label):
            matches[href] = None
    return list(matches)


def open_available_product(driver, urls, retailer, term):
    for url in urls:
        driver.get(url)
        try:
            WebDriverWait(driver, 4).until(
                lambda current_driver: visible_button(current_driver, ADD_BUTTON)
            )
        except TimeoutException:
            continue
        return url
    raise AssertionError(f"No available {term} listing from {retailer} had an Add to cart button.")


def test_add_product_to_cart_and_remove_it():
    driver = create_chrome()
    wait = WebDriverWait(driver, 25, ignored_exceptions=(StaleElementReferenceException,))
    products = []

    retailer = WALMART_RETAILER
    for term in SHOPPING_LIST:
        driver.get(f"{INSTACART_URL}store/{retailer}/storefront")
        search = wait.until(
            lambda current_driver: sign_in_is_visible(current_driver)
            or visible_button(current_driver, SEARCH_BOX),
            f"Expected a search box at {retailer}.",
        )
        if search is True:
            wait_for_manual_sign_in(driver)
            driver.get(f"{INSTACART_URL}store/{retailer}/storefront")
            search = wait.until(EC.element_to_be_clickable(SEARCH_BOX))
        search.clear()
        search.send_keys(term)
        sleep(STEP_PAUSE_SECONDS)
        search.send_keys(Keys.RETURN)
        wait.until(lambda current_driver: parse_qs(urlsplit(current_driver.current_url).query)
                   .get("k") == [term], f"Expected search results for {term}.")
        product_urls = wait.until(
            lambda current_driver: matching_product_urls(current_driver, retailer, term),
            f"Expected a {term} product from {retailer}.",
        )
        print(f"Found {term} results at {retailer}.", flush=True)
        sleep(STEP_PAUSE_SECONDS)
        product_url = open_available_product(driver, product_urls, retailer, term)
        product_name = " ".join(
            wait.until(EC.visibility_of_element_located((By.TAG_NAME, "h1"))).text.split()
        )
        previous_count = wait.until(
            lambda current_driver: count_if_available(current_driver),
            "Expected the cart item count to be available.",
        )[0]
        add_product(driver, wait, product_url, previous_count)
        products.append(product_name)
        print(f"Added {product_name} from {retailer}.", flush=True)
        sleep(STEP_PAUSE_SECONDS)

    wait.until(lambda current_driver: visible_button(current_driver, CART_BUTTON)).click()
    wait.until(
        lambda current_driver: all(cart_product(current_driver, name) for name in products),
        "Expected both products in the Walmart cart.",
    )
    print(f"Removal starts in {CART_PREVIEW_SECONDS} seconds.", flush=True)
    sleep(CART_PREVIEW_SECONDS)
    remove_products(driver, products)


def count_if_available(driver):
    count = cart_count(driver)
    if count is not None:
        return (count,)
    return None


def remove_products(driver, products):
    started = monotonic()
    deadline = started + REMOVAL_TIMEOUT_SECONDS
    for name in reversed(products):
        wait = WebDriverWait(
            driver, max(0, deadline - monotonic()), poll_frequency=0.1,
            ignored_exceptions=(StaleElementReferenceException,),
        )
        remove_button = wait.until(
            lambda current_driver: cart_product(current_driver, name),
            f"Expected to find {name} with a price and Remove control in the cart.",
        )
        remove_button.click()

    wait = WebDriverWait(
        driver, max(0, deadline - monotonic()), poll_frequency=0.1,
        ignored_exceptions=(StaleElementReferenceException,),
    )
    wait.until(
        lambda current_driver: all(not cart_product(current_driver, name) for name in products),
        "Expected both products to disappear from the Walmart cart.",
    )

    elapsed = monotonic() - started
    assert elapsed < REMOVAL_TIMEOUT_SECONDS, (
        f"Both products were removed in {elapsed:.2f} seconds, exceeding the "
        f"{REMOVAL_TIMEOUT_SECONDS}-second limit."
    )
    print(f"Removed both products in {elapsed:.2f} seconds.", flush=True)
