import unittest

from sites.excesselite.mappers.surplus_api_mapper import (
    build_dedupe_key,
    map_excesselite_row_to_create_lead_dto,
)


class SurplusApiMapperTests(unittest.TestCase):
    def test_mapper_autofills_required_fields(self):
        dto = map_excesselite_row_to_create_lead_dto({})

        self.assertEqual(dto["lead"]["source"], "excesselite")
        self.assertEqual(dto["lead"]["status"], "new")
        self.assertEqual(dto["lead"]["foreclosure_type"], "unknown")
        self.assertEqual(dto["property"]["address"], "UNKNOWN ADDRESS")
        self.assertEqual(dto["contacts"][0]["first_name"], "Unknown")
        self.assertEqual(dto["auction"]["surplus"][0]["amount"], 0.0)
        self.assertIn("property.address", dto["_meta"]["autofilled_fields"])

    def test_dedupe_key_stability(self):
        row = {
            "Case Number": "2024-12345",
            "Property Street": "123 Main St",
            "Property State": "FL",
            "County": "Miami-Dade",
            "Source": "https://example.com/lead/1",
        }
        dto_a = map_excesselite_row_to_create_lead_dto(row)
        dto_b = map_excesselite_row_to_create_lead_dto(dict(row))

        self.assertEqual(build_dedupe_key(dto_a), build_dedupe_key(dto_b))


if __name__ == "__main__":
    unittest.main()
