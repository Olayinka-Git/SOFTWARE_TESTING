# Instacart Canada Software Testing Project

Group 5's software testing project evaluates two grocery shopping workflows on [Instacart Canada](https://www.instacart.ca/). The project combines manual test cases, browser automation with Python and Selenium WebDriver, and defect and usability reporting.

## Test coverage

| Workflow | Expected result |
| --- | --- |
| Search for `milk` and open the first product result | The selected product's detail page opens and shows the corresponding product name. |
| Add a product to the cart, verify it, and remove it | The selected product appears in the cart after adding it and is absent after removal. |

## Run the Instacart automation

Install Python 3 and Google Chrome. From the repository root, install Selenium and run the Instacart scripts:

```bash
python3 -m pip install selenium
python3 test_instacart.py
python3 test_instacart2.py
```

If a script uses a local ChromeDriver path, update it for your machine. The bundled ChromeDriver is for Apple Silicon Macs.

## Record test results

Record the test case, browser, date, expected result, actual result, and pass/fail status. For failures, capture reproduction steps and a screenshot when available. Note the selected store or postal code when it affects product availability.
