
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


WALMART_URL = "https://www.walmart.ca/"


def create_attached_chrome():
    options = webdriver.ChromeOptions()
    options.debugger_address = "127.0.0.1:9222"
    return webdriver.Chrome(options=options)


def open_walmart(driver):
    if (
        "walmart.ca" not in driver.current_url.lower()
        or "blocked" in driver.current_url.lower()
        or "verify your identity" in driver.title.lower()
    ):
        driver.get(WALMART_URL)

    wait = WebDriverWait(driver, 20)
    wait.until(lambda current_driver: current_driver.title)

    if (
        "blocked" in driver.current_url.lower()
        or "verify your identity" in driver.title.lower()
    ):
        pytest.skip("Walmart is showing a bot-verification page")

    return wait


def test_walmart_homepage():
    driver = create_attached_chrome()

    try:
        wait = open_walmart(driver)
        driver.maximize_window()

        assert "walmart.ca" in driver.current_url.lower()

        search = wait.until(
            EC.visibility_of_element_located(
                (By.CSS_SELECTOR, "input[type='search'], input[role='searchbox']")
            )
        )
        assert search.is_displayed()

        print("Page Title:", driver.title)
        print("Current URL:", driver.current_url)
        print("Selenium test passed!")
    finally:
        pass


def test_search_for_milk_and_open_product():
    driver = create_attached_chrome()

    try:
        wait = open_walmart(driver)
        driver.maximize_window()

        search = wait.until(
            EC.visibility_of_element_located(
                (By.CSS_SELECTOR, "input[type='search'], input[role='searchbox']")
            )
        )
        search.clear()
        search.send_keys("milk")
        search.send_keys(Keys.RETURN)

        wait.until(EC.url_contains("search"))

        results = wait.until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "[data-testid='search-results'] a, [data-automation-id='product-title']")
            )
        )
        assert results

        first_product = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-automation-id='product-title']")
            )
        )
        first_product.click()

        wait.until(EC.url_changes(driver.current_url))
        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "h1, [data-automation-id='product-title']")
            )
        )

        product_name = driver.find_element(By.CSS_SELECTOR, "h1").text
        assert product_name

        print("Opened product:", product_name)
    finally:
        pass


def test_add_and_remove_product_from_cart():
    driver = create_attached_chrome()

    try:
        wait = open_walmart(driver)
        driver.maximize_window()

        search = wait.until(
            EC.visibility_of_element_located(
                (By.CSS_SELECTOR, "input[type='search'], input[role='searchbox']")
            )
        )
        search.clear()
        search.send_keys("milk")
        search.send_keys(Keys.RETURN)

        first_product = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-automation-id='product-title']")
            )
        )
        first_product.click()

        wait.until(EC.url_changes(driver.current_url))
        add_button = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR,
                 "[data-automation-id='add-to-cart'], "
                 "button[aria-label*='Add'], "
                 "button[aria-label*='cart']")
            )
        )
        add_button.click()

        cart = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR,
                 "[data-automation-id='cart'], "
                 "button[aria-label*='Cart'], "
                 "a[aria-label*='Cart']")
            )
        )
        cart.click()

        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR,
                 "[data-automation-id='cart-item'], "
                 "[data-testid='cart-item']")
            )
        )

        remove_button = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH,
                 "//button[contains(translate(normalize-space(@aria-label), "
                 "'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'remove')]")
            )
        )
        remove_button.click()

        wait.until(
            EC.invisibility_of_element_located(
                (By.CSS_SELECTOR,
                 "[data-automation-id='cart-item'], "
                 "[data-testid='cart-item']")
            )
        )

        print("Product added and removed successfully")
    finally:
        pass

