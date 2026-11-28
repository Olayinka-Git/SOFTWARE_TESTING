from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


INSTACART_URL = "https://www.instacart.ca/"


def create_chrome():
    options = webdriver.ChromeOptions()
    options.add_experimental_option("detach", True)
    return webdriver.Chrome(options=options)


def open_instacart(driver):
    if "instacart.ca" not in driver.current_url.lower():
        driver.get(INSTACART_URL)

    return WebDriverWait(driver, 20)


def test_search_for_milk_and_open_product():
    driver = create_chrome()

    try:
        wait = open_instacart(driver)
        driver.maximize_window()

        if "/products/" in driver.current_url:
            body_text = " ".join(
                driver.find_element(By.TAG_NAME, "body").text.split()
            ).lower()
            assert "milk" in body_text
            assert "description" in body_text or "details" in body_text or len(body_text) > 100
            print("Opened product:", driver.title)
            print("Product description/details page:", driver.current_url)
            return

        search = wait.until(
            EC.visibility_of_element_located(
                (
                    By.CSS_SELECTOR,
                    "input[placeholder*='Search'], input[type='search']",
                )
            )
        )
        assert search.is_displayed()

        search.clear()
        search.send_keys("milk")
        search.send_keys(Keys.RETURN)

        wait.until(EC.url_contains("k=milk"))

        product_links = wait.until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "a[href*='/products/']")
            )
        )

        first_product = None
        first_product_url = None
        for link in product_links:
            try:
                href = link.get_attribute("href") or ""
                if link.is_displayed() and "/products/" in href:
                    first_product = link
                    first_product_url = href
                    break
            except Exception:
                continue

        assert first_product is not None, "No product was found"

        product_name = " ".join(first_product.text.split())
        print("Clicking first product:", product_name)
        print("First product URL:", first_product_url)

        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'})", first_product
        )

        try:
            first_product = wait.until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, "a[href*='/products/']")
                )
            )
            first_product.click()
        except Exception:
            driver.execute_script("arguments[0].click()", first_product)

        if "/products/" not in driver.current_url:
            driver.get(first_product_url)

        wait.until(EC.url_contains("/products/"))
        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "h1, [role='main'], body")
            )
        )
        wait.until(lambda current_driver: len(current_driver.title.strip()) > 0)
        driver.execute_script("window.scrollTo(0, 0)")

        body_text = " ".join(
            driver.find_element(By.TAG_NAME, "body").text.split()
        ).lower()

        assert "milk" in body_text
        assert "description" in body_text or "details" in body_text or len(body_text) > 100

        print("Opened product:", product_name)
        print("Product name/page title:", driver.title)
        print("Product description/details page:", driver.current_url)
    finally:
        # Keep the Chrome window open so the product details remain visible.
        pass

