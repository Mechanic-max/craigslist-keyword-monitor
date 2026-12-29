import csv
import os
import re
import time

import requests
from scrapy.selector import Selector
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By


class Craigslist:
    file_path = "Data.csv"
    country = "Canada"
    headers = {
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;q=0.9,"
            "image/avif,image/webp,image/apng,*/*;q=0.8,"
            "application/signed-exchange;v=b3;q=0.7"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Cache-Control": "max-age=0",
        "Connection": "keep-alive",
        "DNT": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/122.0.0.0 Safari/537.36"
        ),
        "sec-ch-ua": '"Chromium";v="122", "Not(A:Brand";v="24", "Google Chrome";v="122"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
    }

    def start(self):
        options = Options()
        options.add_experimental_option("detach", True)
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/96.0.4664.110 Safari/537.36"
        )
        options.add_argument("start-maximized")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-infobars")
        options.add_argument("--ignore-certificate-errors")
        self.driver = webdriver.Chrome(options=options)

    def target_url(self, url):
        attempts = 0
        while attempts < 3:
            response = requests.get(url, headers=self.headers, timeout=30)
            status_code = response.status_code
            print("Status Code:", status_code)
            print(f"Request Number/Total Request: {attempts + 1}/3\n")
            if status_code == 200:
                self.run_main(response)
                break
            print(f"\nRetrying request after error status code: {status_code}\n")
            attempts += 1
        else:
            print("Failed to get a successful response after 3 attempts.")

    def run_main(self, response):
        resp = Selector(text=response.content)
        city_count = 1
        self.country = "Canada" if "CA" in response.url else "US"

        total_cities = resp.xpath(
            f"//h2[contains(text(),'{self.country}')]//following-sibling::div[1]//ul/li/a/@href"
        ).getall()
        for city in total_cities:
            print(f"\nCurrently Scraping City: {city}")
            print(f"Current/Total cities: {city_count}/{len(total_cities)}")
            city_response = requests.get(
                str(city).strip(), headers=self.headers, timeout=30
            )
            city_count += 1
            self.categories(city_response, city)

    def categories(self, response, city):
        resp = Selector(text=response.content)
        url = response.url

        with open("input.csv", "r", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                if len(row) < 2:
                    continue
                category = str(row[0]).strip()
                keyword = str(row[1]).strip()

                category_xpath = f"//a[contains(@data-alltitle,'{category}')]/@href"
                category_page = resp.xpath(category_xpath).extract_first()
                print("Currently Scraping Category:", category)

                if not category_page or "#" in str(category_page).strip():
                    category_xpath = (
                        f"//a[contains(@data-alltitle,'{category.lower()}')]/@href"
                    )
                    category_page = resp.xpath(category_xpath).extract_first()

                if not category_page:
                    print(f"Could not find a page for category '{category}'. Skipping.")
                    continue

                if not category_page.startswith(("http:", "https:")):
                    category_page = re.sub(r"^\/", "", str(category_page))
                    category_page = str(url) + str(category_page).strip()

                if "#search=" not in category_page:
                    category_page += "#search=1~thumb~0~0"

                print("Scraped Category URL:", category_page)
                self.driver.get(category_page)
                time.sleep(7)
                html = self.driver.page_source
                page_selector = Selector(text=html)

                self.next_page_button(category, keyword, page_selector, city)

    def next_page_button(self, category, keyword, response, city):
        self.scrap(category, keyword, response, city)
        html = self.driver.page_source
        response = Selector(text=html)
        button_disabled = response.xpath(
            "//button[@class='bd-button cl-next-page icon-only bd-disabled']/@class"
        ).extract_first()
        if not button_disabled:
            next_buttons = self.driver.find_elements(
                By.XPATH, "//button[@class='bd-button cl-next-page icon-only']"
            )
            if next_buttons:
                next_buttons[0].click()
                time.sleep(6)
                html = self.driver.page_source
                response = Selector(text=html)
                self.next_page_button(category, keyword, response, city)

    def scrap(self, category, keyword, response, city):
        search_results = response.css("li.cl-static-search-result")
        print(f"Number of search results: {len(search_results)}")

        if not self.check_csv_file_exist():
            self.create_csv_file()
            self.add_urls(category, keyword, response, city)
        else:
            self.check_current_urls_exist_in_csv(category, keyword, response, city)

    def _extract_matching_posts(self, resp, keyword):
        links = []
        post_titles = []
        xpaths = [
            f"//div[@class='title' and contains(text(),'{keyword}')]/parent::a",
            f"//div[@class='title' and contains(text(),'{keyword.lower()}')]/parent::a",
            f"//div[@class='title' and contains(text(),'{keyword.title()}')]/parent::a",
        ]

        for keyword_xpath in xpaths:
            post_links = resp.xpath(keyword_xpath)
            for li in post_links:
                link = li.xpath(".//@href").extract_first()
                post_title = li.xpath(".//div/text()").extract_first()
                if link and link not in links:
                    links.append(link)
                    post_titles.append(post_title)

        return links, post_titles

    def check_current_urls_exist_in_csv(self, category, keyword, response, city):
        links, post_titles = self._extract_matching_posts(response, keyword)

        existing_urls = {}
        with open(self.file_path, "r", newline="", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                if len(row) >= 7:
                    existing_urls[row[6]] = row[5]

        for idx, url in enumerate(links):
            post_title = post_titles[idx]
            if url in existing_urls and existing_urls[url] == post_title:
                print("URL already exists:", url)
            else:
                self.add_url_to_csv(city, category, keyword, post_title, url)

    def add_urls(self, category, keyword, response, city):
        links, post_titles = self._extract_matching_posts(response, keyword)
        for idx, link in enumerate(links):
            self.add_url_to_csv(city, category, keyword, post_titles[idx], link)

    def create_csv_file(self):
        with open(self.file_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(
                [
                    "Country",
                    "City",
                    "City Link",
                    "Category",
                    "Keyword",
                    "Post_title",
                    "Link",
                ]
            )
        print(f"File '{self.file_path}' created.")

    def check_csv_file_exist(self):
        if os.path.exists(self.file_path):
            print(f"File '{self.file_path}' already exists.")
            return True
        return False

    def add_url_to_csv(self, city, category, keyword, post_title, link):
        if city:
            match = re.search(r"\/\/([^\.]+)", str(city))
            city_name = match.group(1) if match else city
        else:
            city_name = None

        with open(self.file_path, "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(
                [self.country, city_name, city, category, keyword, post_title, link]
            )

    def exit(self):
        self.driver.quit()


if __name__ == "__main__":
    scraper = Craigslist()
    urls = [
        "https://www.craigslist.org/about/sites#CA",
        "https://www.craigslist.org/about/sites#USA",
    ]
    for url in urls:
        scraper.start()
        try:
            scraper.target_url(url)
        finally:
            scraper.exit()
