import scrapy
from walmart_crawl.items import BookItem


class BooksSpider(scrapy.Spider):
    name = "books"
    allowed_domains = ["books.toscrape.com"]
    start_urls = ["https://books.toscrape.com/"]

    custom_settings = {
        
        "FEEDS": {
    "data/%(name)s_%(time)s.jsonl": {
        "format": "jsonlines",
        "encoding": "utf-8",
        "overwrite": True,
    },
    "data/%(name)s_%(time)s.csv": {
        "format": "csv",
        "encoding": "utf-8",
        "overwrite": True,
    },
},



        "CONCURRENT_REQUESTS": 16,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 8,
        "CONCURRENT_REQUESTS_PER_IP": 0,  # keep 0 unless crawling via multiple domains/IP logic

        # Politeness
        "DOWNLOAD_DELAY": 0.25,
        "RANDOMIZE_DOWNLOAD_DELAY": True,

        # AutoThrottle (dynamic politeness)
        "AUTOTHROTTLE_ENABLED": True,
        "AUTOTHROTTLE_TARGET_CONCURRENCY": 2.0,
        "AUTOTHROTTLE_START_DELAY": 0.25,
        "AUTOTHROTTLE_MAX_DELAY": 10.0,

        # Helpful for learning
        "AUTOTHROTTLE_DEBUG": True,
    }

    # ---------------------------
    # Error handling (errback)
    # ---------------------------
    def handle_error(self, failure):
        request = failure.request
        self.logger.error(
            "Request failed",
            extra={
                "url": request.url,
                "exception": repr(failure.value),
            },
        )

    # ---------------------------
    # Main callback
    # ---------------------------
    def parse(self, response):
        # Extract book data
        for book in response.css("article.product_pod"):
            availability = " ".join(
                t.strip()
                for t in book.css("p.instock.availability::text").getall()
                if t.strip()
            )

            
            item = BookItem()
            item["title"] = book.css("h3 a::attr(title)").get()
            item["price"] = book.css("p.price_color::text").get()
            item["availability"] = availability
            item["page_url"] = response.url
            
            yield item
            

        if response.meta.get("depth", 0) == 0:
            bad = BookItem(title="", price=None, availability="", page_url=response.url)
            yield bad

        next_url = response.css("li.next a::attr(href)").get()
        if next_url:
            yield response.follow(
                next_url,
                callback=self.parse,
                errback=self.handle_error,
            )
