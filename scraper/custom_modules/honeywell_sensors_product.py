from scraper.products_extractor import ProductsExtractor
import lxml.html.clean as clean
import collections
import json
import time


class HoneywellProductExtractor(ProductsExtractor):
    def __init__(self, http_tools):
        self.http_tools = http_tools

    def run(self, url, page_html, json_cfg, website_name):
        self.url = url
        self.page_html = page_html
        self.json_cfg = json_cfg
        self.website_name = website_name
        self.tree = self.build_tree()
        self.cleaner = clean.Cleaner(safe_attrs_only=True, style=False, page_structure=False, safe_attrs=frozenset())

        cur_webdriver = self.http_tools.dynamic_scraper.current_webdriver
        time.sleep(3)

        products = []

        button_adv = cur_webdriver.find_elements_by_xpath("//button[@ng-click='base.hideCookieMessage()']")
        if button_adv:
            button_adv[0].click()

        cur_webdriver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

        while True:
            product_table_rows = cur_webdriver.find_elements_by_xpath("//table//tr/td/a")

            for table_row in product_table_rows:
                table_row.click()
                time.sleep(3)

                self.page_html = cur_webdriver.page_source
                self.tree = self.build_tree()

                base_product = self.create_product_object()
                products.append(base_product)

                button_close = cur_webdriver.find_element_by_xpath("//a[@ng-click='sku.done()']/img")
                button_close.click()
                time.sleep(3)

            button_next = cur_webdriver.find_element_by_xpath("//a[@ng-click='selectPage(page + 1, $event)']")
            if button_next.get_attribute('disabled'):
                break

            button_next.click()
            time.sleep(3)


        return products


if __name__ == '__main__':
    import scraper.http_tools

    url = 'https://www.cpq.honeywell.com/eCommerce#/sub/a1m36000000COENAA4/terminal-node/a1m1R000003ViT9QAK'
    http_tools = scraper.http_tools.HttpTools()

    l = HoneywellProductExtractor(http_tools)
    config = {
        "variant_settings": {
            "rules": "noHtml noNewLines strip", "xpath": "//div[@class='col-md-12 productdetails-title']",
            "product_code": "substring-after(//div[@class='col-md-12 productdetails-title']/b/text(),'- ')"
        }, "product_selectors": {
            "name": {
                "rules": "noHtml noNewLines strip", "xpath": "//div[@class='col-md-12 productdetails-title']/b/text()",
                "kwargs": ""
            }, "category1": {
                "rules": "noHtml noNewLines strip", "xpath": "", "kwargs": ""
            }, "category2": {
                "rules": "noHtml noNewLines strip",
                "xpath": "//ol[@class='ab-nav breadcrumb']//span[@class='ng-binding ng-scope']/text()", "kwargs": ""
            }, "description": {
                "rules": "noHtml noNewLines strip cleanStyle cleanTables",
                "xpath": "//div[@class='productdetails-description-clone ng-binding']", "kwargs": {
                    "multiline": True
                }
            }, "image_file_name_1": {
                "rules": "noNewLines strip", "xpath": "//div[@class='thumbnail productdetails-thumbnail pull-left']/img/@src",
                "kwargs": ""
            }
        }, "additional_selectors": {
            "Color": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Color']/following-sibling::td/span[last()]/text()"
            }, "price": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//td[@class='borderless price price-val ng-binding']/text()"
            }, "Display": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Display']/following-sibling::td/span[last()]/text()"
            }, "Features": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Features']/following-sibling::td/span[last()]/text()"
            }, "Includes": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Includes']/following-sibling::td/span[last()]/text()"
            }, "Datasheet": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//h4[contains(text(),'Datasheet')]/following-sibling::div//a/@href"
            }, "Application": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Application']/following-sibling::td/span[last()]/text()"
            }, "Sensor Type": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Sensor Type']/following-sibling::td/span[last()]/text()"
            }, "For_Use_With": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='For Use With']/following-sibling::td/span[last()]/text()"
            }, "Bulb_Diameter": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Bulb Diameter']/following-sibling::td/span[last()]/text()"
            }, "Mounting_Type": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Mounting Type']/following-sibling::td/span[last()]/text()"
            }, "Overall_Depth": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Overall Depth']/following-sibling::td/span[last()]/text()"
            }, "Overall_Width": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Overall Width']/following-sibling::td/span[last()]/text()"
            }, "Response Time": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Response Time']/following-sibling::td/span[last()]/text()"
            }, "Overall_Height": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Overall Height']/following-sibling::td/span[last()]/text()"
            }, "Product_Action": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Product Action']/following-sibling::td/span[last()]/text()"
            }, "Connection_Size": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Connection Size']/following-sibling::td/span[last()]/text()"
            }, "Connection_Type": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Connection Type']/following-sibling::td/span[last()]/text()"
            }, "Number_of_Pipes": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Number of Pipes']/following-sibling::td/span[last()]/text()"
            }, "Capillary_Length": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Capillary Length']/following-sibling::td/span[last()]/text()"
            }, "Relay_Rated_Load": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Relay Rated Load']/following-sibling::td/span[last()]/text()"
            }, "Air_Connection_Type": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Air Connection Type']/following-sibling::td/span[last()]/text()"
            }, "Control_System_Type": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Control System Type']/following-sibling::td/span[last()]/text()"
            }, "Installation_Manual": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//h4[contains(text(),'Installation Manual')]/following-sibling::div//a/@href"
            }, "Regulatory_Approvals": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Regulatory Approvals']/following-sibling::td/span[last()]/text()"
            }, "Airflow_Usage_Capacity": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Airflow Usage Capacity']/following-sibling::td/span[last()]/text()"
            }, "Probe_Insertion_Length": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Probe Insertion Length']/following-sibling::td/span[last()]/text()"
            }, "Supply_Voltage_Frequency": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Supply Voltage Frequency']/following-sibling::td/span[last()]/text()"
            }, "Temperature_Sensor_Output": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Temperature Sensor Output']/following-sibling::td/span[last()]/text()"
            }, "Maximum_Operating_Humidity": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Maximum Operating Humidity']/following-sibling::td/span[last()]/text()"
            }, "Maximum_Operating_Pressure": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Maximum Operating Pressure']/following-sibling::td/span[last()]/text()"
            }, "Minimum_Operating_Humidity": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Minimum Operating Humidity']/following-sibling::td/span[last()]/text()"
            }, "Relay_Output_Configuration": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Relay Output Configuration']/following-sibling::td/span[last()]/text()"
            }, "Temperature_Sensor_Element": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Temperature Sensor Element']/following-sibling::td/span[last()]/text()"
            }, "Temperature Sensor Accuracy": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Temperature Sensor Accuracy']/following-sibling::td/span[last()]/text()"
            }, "Air_Connections_Outer_Diameter": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Air Connections Outer Diameter']/following-sibling::td/span[last()]/text()"
            }, "Maximum_Output_Pressure_Rating": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Maximum Output Pressure Rating']/following-sibling::td/span[last()]/text()"
            }, "Maximum_Supply_Pressure_Rating": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Maximum Supply Pressure Rating']/following-sibling::td/span[last()]/text()"
            }, "Minimum_Output_Pressure_Rating": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Minimum Output Pressure Rating']/following-sibling::td/span[last()]/text()"
            }, "Minimum_Supply_Pressure_Rating": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Minimum Supply Pressure Rating']/following-sibling::td/span[last()]/text()"
            }, "Maximum_Operating_Ambient_Temperature": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Maximum Operating Ambient Temperature']/following-sibling::td/span[last()]/text()"
            }, "Minimum_Operating_Ambient_Temperature": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Minimum Operating Ambient Temperature']/following-sibling::td/span[last()]/text()"
            }, "Maximum_Shipping_&_Storage_Temperature": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Maximum Shipping & Storage Temperature']/following-sibling::td/span[last()]/text()"
            }, "Minimum_Shipping_&_Storage_Temperature": {
                "index": "0", "rules": "noHtml noNewLines strip",
                "xpath": "//table[@class='table table-striped']//tr/td[.='Minimum Shipping & Storage Temperature']/following-sibling::td/span[last()]/text()"
            }
        }
    }
    html, _, _ = http_tools.get_page_html(url, use_selenium=True)
    l.run(url, html, config, 'ws')
