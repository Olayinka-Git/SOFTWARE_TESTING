# Walmart Canada Software Testing Project

Group 5's software testing project evaluates two grocery shopping workflows on [Walmart Canada](https://www.walmart.ca/). The project combines manual test cases, browser automation with Python and Selenium WebDriver, and defect and usability reporting.

## Test coverage

| Workflow | Expected result |
| --- | --- |
| Search for `milk` and open the first product result | The selected product's detail page opens and shows the corresponding product name. |
| Add a product to the cart, verify it, and remove it | The selected product appears in the cart after adding it and is absent after removal. |

## Run the Walmart automation

Install Python 3 and Google Chrome, then run these commands from the repository root:

```bash
python3 -m pip install selenium
python3 test_walmart.py
```

If the script uses a local ChromeDriver path, update it for your machine. The bundled ChromeDriver is for Apple Silicon Macs.

## Record test results

Record the test case, browser, date, expected result, actual result, and pass/fail status. For failures, capture reproduction steps and a screenshot when available. Note the selected store or postal code when it affects product availability.
