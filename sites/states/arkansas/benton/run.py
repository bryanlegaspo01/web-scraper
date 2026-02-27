from .scraper import BentonScraper
from .serializer import BentonSerializer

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
            print("\n🔍 Initiating Phase 2: Enriching data with county records...")
            scraper.enrich_with_county_data()
            
            count = len(scraper.data)
            print(f"\n🎉 SUCCESS: Extracted and enriched {count} high-value leads.")
            
            # Save as JSON and CSV
            serializer.save_json(scraper.data)
            serializer.save_csv(scraper.data)
        else:
            print("\n⚠️ WARNING: No leads matched your criteria.")

    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
    finally:
        # 4. Clean up
        scraper.close()
        print("--- FINISHED ---")

if __name__ == "__main__":
    main()