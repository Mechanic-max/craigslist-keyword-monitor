import csv
import os
import re

import requests
from scrapy.selector import Selector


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
        "Cache-Control": "max-age=0",
        "Connection": "keep-alive",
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
            print(f"Current/Total cities: {city_count}/{len(total_cities)}\n")
            city_response = requests.get(
                str(city).strip(), headers=self.headers, timeout=30
            )
            city_count += 1
            self.categories(city_response, city)

    def categories(self, response, city):
        resp = Selector(text=response.content)
        base_url = response.url

        with open("input.csv", "r", encoding="utf-8") as input_file:
            reader = csv.reader(input_file, delimiter=",")
            for row in reader:
                if len(row) < 2:
                    continue
                category = str(row[0]).strip()
                keyword = str(row[1]).strip()
                keyword_xpath = f"//a[contains(@data-alltitle,'{category}')]/@href"
                keyword_page = resp.xpath(keyword_xpath).extract_first()
                print("\nCurrently Scraping Category:", category)

                if not keyword_page or "#" in str(keyword_page).strip():
                    keyword_xpath = (
                        f"//a[contains(@data-alltitle,'{category.lower()}')]/@href"
                    )
                    keyword_page = resp.xpath(keyword_xpath).extract_first()

                if not keyword_page:
                    print(f"Category page not found for '{category}'. Skipping.")
                    continue

                if "https:" not in keyword_page:
                    keyword_page = re.sub(r"^\/", "", str(keyword_page))
                    keyword_page = str(base_url) + str(keyword_page).strip()

                print("Scraped Category URL:", keyword_page)
                page_response = requests.get(
                    str(keyword_page).strip(), headers=self.headers, timeout=30
                )
                self.scrap(category, keyword, page_response, city)

    def scrap(self, category, keyword, response, city):
        if not self.check_csv_file_exist():
            self.create_csv_file()
            self.add_urls(category, keyword, response, city)
        else:
            print("File already exists.")
            self.check_current_urls_exist_in_csv(category, keyword, response, city)

    def _extract_matching_posts(self, response, keyword):
        resp = Selector(text=response.content)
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
                    "category",
                    "keyword",
                    "post_title",
                    "link",
                ]
            )
        print(f"File '{self.file_path}' created.")

    def check_csv_file_exist(self):
        if os.path.exists(self.file_path):
            print(f"File '{self.file_path}' already exists.")
            return True
        return False

    def add_url_to_csv(self, city, category, keyword, post_title, link):
        match = re.search(r"\/\/([^\.]+)", str(city)) if city else None
        city_name = match.group(1) if match else None

        with open(self.file_path, "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(
                [self.country, city_name, city, category, keyword, post_title, link]
            )


if __name__ == "__main__":
    scraper = Craigslist()
    urls = [
        "https://www.craigslist.org/about/sites#CA",
        "https://www.craigslist.org/about/sites#USA",
    ]
    for url in urls:
        scraper.target_url(url)
