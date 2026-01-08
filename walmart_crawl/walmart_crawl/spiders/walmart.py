import json
import math
import scrapy
from urllib.parse import urlencode


class WalmartSpider(scrapy.Spider):
    name = "walmart"

    custom_settings = {
        "FEEDS": {
            "data/%(name)s_%(time)s.csv": {"format": "csv"},
        }
    }

    def start_requests(self):
        keyword_list = ["laptop"]
        for keyword in keyword_list:
            payload = {
                "q": keyword,
                "sort": "best_seller",
                "page": 1,
                "affinityOverride": "default",
            }
            walmart_search_url = "https://www.walmart.com/search?" + urlencode(payload)

            yield scrapy.Request(
                url=walmart_search_url,
                callback=self.parse_search_results,
                meta={"keyword": keyword, "page": 1},
            )

    def parse_search_results(self, response):
        page = response.meta["page"]
        keyword = response.meta["keyword"]

        script_tag = response.xpath('//script[@id="__NEXT_DATA__"]/text()').get()
        if not script_tag:
            return

        json_blob = json.loads(script_tag)

        # Product list from search results
        product_list = (
            json_blob["props"]["pageProps"]["initialData"]["searchResult"]["itemStacks"][0]["items"]
        )

        # Request product pages
        for idx, product in enumerate(product_list):
            canonical = product.get("canonicalUrl", "")
            if not canonical:
                continue

            walmart_product_url = "https://www.walmart.com" + canonical.split("?")[0]

            yield scrapy.Request(
                url=walmart_product_url,
                callback=self.parse_product_data,
                meta={"keyword": keyword, "page": page, "position": idx + 1},
            )

        # Pagination (cap at 5 pages)
        if page == 1:
            total_product_count = json_blob["props"]["pageProps"]["initialData"]["searchResult"][
                "itemStacks"
            ][0]["count"]

            max_pages = math.ceil(total_product_count / 40)
            max_pages = min(max_pages, 5)

            # NOTE: range end is exclusive, so this will request 2..max_pages
            for p in range(2, max_pages + 1):
                payload = {
                    "q": keyword,
                    "sort": "best_seller",
                    "page": p,
                    "affinityOverride": "default",
                }
                walmart_search_url = "https://www.walmart.com/search?" + urlencode(payload)

                yield scrapy.Request(
                    url=walmart_search_url,
                    callback=self.parse_search_results,
                    meta={"keyword": keyword, "page": p},
                )

    def parse_product_data(self, response):
        script_tag = response.xpath('//script[@id="__NEXT_DATA__"]/text()').get()
        if not script_tag:
            return

        json_blob = json.loads(script_tag)

        raw_product_data = json_blob["props"]["pageProps"]["initialData"]["data"]["product"]

        price_info = raw_product_data.get("priceInfo", {}).get("currentPrice", {}) or {}
        image_info = raw_product_data.get("imageInfo", {}) or {}

        yield {
            "keyword": response.meta["keyword"],
            "page": response.meta["page"],
            "position": response.meta["position"],
            "id": raw_product_data.get("id"),
            "type": raw_product_data.get("type"),
            "name": raw_product_data.get("name"),
            "brand": raw_product_data.get("brand"),
            "averageRating": raw_product_data.get("averageRating"),
            "manufacturerName": raw_product_data.get("manufacturerName"),
            "shortDescription": raw_product_data.get("shortDescription"),
            "thumbnailUrl": image_info.get("thumbnailUrl"),
            "price": price_info.get("price"),
            "currencyUnit": price_info.get("currencyUnit"),
        }
