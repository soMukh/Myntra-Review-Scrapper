from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup as bs
import pandas as pd
import time
import os, sys
from src.exception import CustomException


class ScrapeReviews:
    def __init__(self, product_name: str, no_of_products: int):
        options = Options()
        # Uncomment below for headless mode in deployment
        # options.add_argument('--headless')
        self.driver = webdriver.Chrome(options=options)

        self.product_name = product_name
        self.no_of_products = no_of_products

    def scrape_product_urls(self, product_name):
        try:
            encoded_query = product_name.strip().replace(" ", "-")
            url = f"https://www.myntra.com/{encoded_query}"
            print(f"Navigating to: {url}")
            self.driver.get(url)
            time.sleep(2)

            myntra_text = self.driver.page_source
            myntra_html = bs(myntra_text, "html.parser")

            pclass = myntra_html.findAll("ul", {"class": "results-base"})
            if not pclass:
                raise CustomException("Product list not found. Check class name or page structure.", sys)

            product_urls = []
            for ul in pclass:
                hrefs = ul.find_all("a", href=True)
                for h in hrefs:
                    href = h['href']
                    if not href.startswith('/'):
                        href = '/' + href
                    product_urls.append(href)

            return product_urls

        except Exception as e:
            raise CustomException(e, sys)

    def extract_reviews(self, product_link):
        try:
            productLink = "https://www.myntra.com" + product_link
            print("Opening product page:", productLink)
            self.driver.get(productLink)
            time.sleep(2)

            prodRes_html = bs(self.driver.page_source, "html.parser")

            title_h = prodRes_html.find("title")
            self.product_title = title_h.text.strip() if title_h else "Unknown"

            rating_tag = prodRes_html.find("div", class_="index-overallRating")
            self.product_rating_value = rating_tag.div.text.strip() if rating_tag and rating_tag.div else "Not Available"

            price_tag = prodRes_html.find("span", class_="pdp-price")
            self.product_price = price_tag.text.strip() if price_tag else "Not Available"

            product_reviews = prodRes_html.find("a", class_="detailed-reviews-allReviews")
            return product_reviews if product_reviews else None

        except Exception as e:
            raise CustomException(e, sys)

    def scroll_to_load_reviews(self):
        self.driver.set_window_size(1920, 1080)
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        while True:
            self.driver.execute_script("window.scrollBy(0, 1000);")
            time.sleep(2)
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height

    def extract_products(self, product_reviews):
        try:
            review_href = product_reviews["href"]
            if not review_href.startswith('/'):
                review_href = '/' + review_href
            review_url = "https://www.myntra.com" + review_href

            print("Opening review page:", review_url)
            self.driver.get(review_url)
            self.scroll_to_load_reviews()

            review_html = bs(self.driver.page_source, "html.parser")
            review_blocks = review_html.findAll("div", class_="detailed-reviews-userReviewsContainer")

            reviews = []
            for block in review_blocks:
                rating = block.find("span", class_="user-review-starRating")
                comment = block.find("div", class_="user-review-reviewTextWrapper")
                name_tag = block.find("div", class_="user-review-left")
                name = name_tag.find("span").text.strip() if name_tag and name_tag.find("span") else "No Name"
                date = name_tag.find_all("span")[1].text.strip() if name_tag and len(name_tag.find_all("span")) > 1 else "No Date"

                reviews.append({
                    "Product Name": self.product_title,
                    "Over_All_Rating": self.product_rating_value,
                    "Price": self.product_price,
                    "Date": date,
                    "Rating": rating.text.strip() if rating else "No rating Given",
                    "Name": name,
                    "Comment": comment.text.strip() if comment else "No comment Given",
                })

            return pd.DataFrame(reviews)

        except Exception as e:
            raise CustomException(e, sys)

    def get_review_data(self) -> pd.DataFrame:
        try:
            product_urls = self.scrape_product_urls(self.product_name)
            product_details = []
            review_len = 0

            while review_len < self.no_of_products and review_len < len(product_urls):
                product_url = product_urls[review_len]
                review = self.extract_reviews(product_url)
                if review:
                    product_detail = self.extract_products(review)
                    product_details.append(product_detail)
                else:
                    print(f"Skipping product {review_len + 1} due to missing review link.")
                review_len += 1

            self.driver.quit()

            if product_details:
                data = pd.concat(product_details, axis=0)
                data.to_csv("data.csv", index=False)
                return data
            else:
                raise CustomException("No reviews extracted.", sys)

        except Exception as e:
            self.driver.quit()
            raise CustomException(e, sys)
