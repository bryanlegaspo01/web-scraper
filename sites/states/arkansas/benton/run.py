from .scraper import BentonScraper
from .serializer import BentonSerializer


def main():
    print("--- STARTING BENTON PROCESS ---")

    # 1. Initialize Tools
    scraper = BentonScraper()
    serializer = BentonSerializer(output_dir="data/arkansas/benton/")

    try:
        # 2. Run the Scraper (Download & Extract)
        # This will download the Excel, read it, and fill scraper.data
        scraper.scrape_cosl()

        # 3. Check for Data and Save
        if scraper.data:
            count = len(scraper.data)
            print(
                f"\n🎉 SUCCESS: Extracted {count} high-value leads from the Excel file."
            )

            # Save as JSON
            serializer.save_json(scraper.data)

            # Save as CSV
            serializer.save_csv(scraper.data)
        else:
            print(
                "\n⚠️ WARNING: The process finished, but no leads matched your criteria (check min_amount or county name)."
            )

    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
    finally:
        # 4. Clean up (Close Browser)
        scraper.close()
        print("--- FINISHED ---")


if __name__ == "__main__":
    main()
