from .scraper import BentonScraper
from .serializer import BentonSerializer
import logging

logger = logging.getLogger("benton.run")

def main():
    print("--- STARTING PROCESS ---")
    
    # 1. Initialize Tools
    scraper = BentonScraper()
    serializer = BentonSerializer(output_dir="data/arkansas/processed/")

    try:
        # 2. Run Step 1: Download & Extract from State
        scraper.scrape_cosl()
        
        # 3. Run Step 2: Enrich with County Assessor Data
        if scraper.data:
            total = len(scraper.data)
            print(f"\n🔍 Initiating Phase 2: Enriching data with county records...")
            enriched = scraper.enrich_with_county_data()

            # Validate enrichment: require at least half of records to be enriched
            enrichment_ok = enriched > 0 and enriched >= total // 2
            if not enrichment_ok:
                logger.warning(
                    f"⚠️ Enrichment incomplete: only {enriched}/{total} records enriched. "
                    "Skipping save to avoid persisting unenriched data."
                )
            else:
                print(f"\n🎉 SUCCESS: Extracted and enriched {enriched}/{total} leads.")

                # Save as JSON and CSV in independent blocks so one failure doesn't skip the other
                try:
                    serializer.save_json(scraper.data)
                except Exception as json_err:
                    logger.error(f"Failed to save JSON output: {json_err}", exc_info=True)

                try:
                    serializer.save_csv(scraper.data)
                except Exception as csv_err:
                    logger.error(f"Failed to save CSV output: {csv_err}", exc_info=True)
        else:
            raw_count = len(scraper.data) if scraper.data is not None else 0
            logger.warning(
                f"⚠️ No leads matched your criteria. "
                f"Raw items after filtering: {raw_count}. "
                "Check min_surplus_amount, target_year, and county filters in config."
            )

    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
    finally:
        # 4. Clean up
        scraper.close()
        print("--- FINISHED ---")

if __name__ == "__main__":
    main()