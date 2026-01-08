import re
from scrapy.exceptions import DropItem


class CleanBookPipeline:
    def process_item(self, item, spider):
        spider.crawler.stats.inc_value("items/seen")

        # Clean title
        title = item.get("title")
        if title is not None:
            item["title"] = " ".join(str(title).split())

        # Clean availability
        availability = item.get("availability")
        if availability is None:
            item["availability"] = ""
        else:
            item["availability"] = " ".join(str(availability).split()).lower()

        # Convert price to float (if present)
        price_text = item.get("price")
        if price_text is not None:
            m = re.search(r"(\d+(\.\d+)?)", str(price_text))
            item["price"] = float(m.group(1)) if m else None

        spider.crawler.stats.inc_value("items/cleaned")
        return item


class ValidateBookPipeline:
    def process_item(self, item, spider):
        def drop(reason: str):
            spider.crawler.stats.inc_value("items/dropped")
            spider.crawler.stats.inc_value(f"items/dropped_reason/{reason}")
            raise DropItem(reason)

        if not item.get("title"):
            drop("missing_title")

        if item.get("price") is None:
            drop("missing_or_invalid_price")

        if item["price"] < 0:
            drop("negative_price")

        spider.crawler.stats.inc_value("items/validated")
        return item
