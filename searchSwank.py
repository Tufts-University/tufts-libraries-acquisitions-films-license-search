from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import pandas as pd
import re


def close_gdpr_banner(driver):
    """Close Shadow DOM GDPR banner."""
    try:
        time.sleep(2)
        aside = driver.find_element(By.CSS_SELECTOR, "aside#usercentrics-cmp-ui")
        root = driver.execute_script("return arguments[0].shadowRoot", aside)
        accept = driver.execute_script(
            "return arguments[0].querySelector('button.uc-accept-button#accept');",
            root
        )
        accept.click()
        print("GDPR closed.")
        time.sleep(1)
    except:
        print("No GDPR banner.")



def run_swank_search():





    def scrape_results(driver, wait):
        films = []

        container = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div.carousel-holder.carousel-holder-posters")
            )
        )

        raw_links = container.find_elements(
            By.XPATH,
            ".//div[contains(@class,'panel-carousel-image-holder')]//a[contains(@href,'/details/')]"
        )

        film_links = [
            link for link in raw_links
            if link.is_displayed() and link.size['height'] > 10 and link.size['width'] > 10
        ]


        print(f"Found {len(film_links)} real films.")

        for i in range(len(film_links)):
            print(f"\n---- FILM {i+1} ----")

            # Re-fetch because back() reloads DOM
            container = wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "div.carousel-holder.carousel-holder-posters")
                )
            )
            raw_links = container.find_elements(
                By.XPATH,
                ".//div[contains(@class,'panel-carousel-image-holder')]//a[contains(@href,'/details/')]"
            )

            film_links = [
                link for link in raw_links
                if link.is_displayed() and link.size['height'] > 10 and link.size['width'] > 10
            ]
            link = film_links[i]

            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link)
            time.sleep(0.4)
            link.click()

            film_info = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.film-info"))
            )

            # Build dict for one film
            film_record = {}

            film_record["Detail Page URL"] = driver.current_url
            # Get title (best effort)
            try:
                film_record["Film Title"] = film_info.find_element(By.TAG_NAME, "h1").text.strip()
            except:
                film_record["Film Title"] = ""

            # Extract <h2>/<p> pairs inside div.film-info
            blocks = film_info.find_elements(By.CSS_SELECTOR, "div")

            for b in blocks:
                try:
                    h2 = b.find_element(By.TAG_NAME, "h2").text.strip()
                    p = b.find_element(By.TAG_NAME, "p").text.strip()
                    if h2:
                        film_record[h2] = p
                except:
                    continue

            films.append(film_record)

            driver.back()
            wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "div.carousel-holder.carousel-holder-posters")
                )
            )
            time.sleep(1)

        return films




    film_title = input("Enter film title: ").strip()

    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--headless")

    driver = webdriver.Chrome(service=Service(), options=options)
    wait = WebDriverWait(driver, 25)

    try:
        driver.get("https://www.swank.com/")
        time.sleep(3)

        # 1️⃣ GDPR
        close_gdpr_banner(driver)

        # 2️⃣ Force mobile view so search icon is guaranteed
        driver.set_window_size(400, 1000)
        time.sleep(1)

        # 3️⃣ Scroll to top
        driver.execute_script("window.scrollTo(0,0);")
        time.sleep(1)

        # 4️⃣ Click mobile search icon
        search_icon = wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, "a.nav-search-mobile.visible-xs")
        ))
        search_icon.click()
        print("Search icon clicked.")
        time.sleep(1)

        # 5️⃣ Click the mobile license dropdown
        dropdown = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//a[contains(normalize-space(.), 'Please select')]")
        ))
        dropdown.click()
        print("License dropdown opened.")


        time.sleep(1)

        # 6️⃣ Select "Campus License"
        campus_option = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'College Campus')]"))
        )
        campus_option.click()
        print("Campus License selected.")
        time.sleep(1)


        search_box = wait.until(
            EC.presence_of_element_located((
                By.CSS_SELECTOR, "input[placeholder='Start typing to search']"
            ))
        )


        search_box.clear()
        search_box.send_keys(film_title)
        search_box.send_keys(Keys.RETURN)

        print("Search submitted!")

        time.sleep(3)


        print("Search submitted!")
        time.sleep(3)

        films = scrape_results(driver, wait)

        df = pd.DataFrame(films)

        safe_title = re.sub(r'[\\/*?:"<>|]', "_", film_title)
        filename = f"Swank {safe_title} results.xlsx"

        df.to_excel(filename, index=False)
        print(f"Saved {filename}")

        time.sleep(5)

    finally:
        print("Done.")
        # driver.quit()


if __name__ == "__main__":
    run_swank_search()
