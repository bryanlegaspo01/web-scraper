class HardeeSerializer:
    def serialize(self, data):
        return {
            'county': 'hardee',
            'state': 'florida',
            'parcel_id': data.get('Parcel Number'),
            'alt_id': data.get('alt_id_raw'),
            'file_number': data.get('File Number'),
            'sale_date': data.get('Sale Date'),
            'sale_amount': data.get('sale_amount'), # NEW
            'surplus_amount': data.get('surplus', 0.0),
            'property_location': data.get('mailing_address'),
            'owner_details': {
                'current_owner': data.get('current_owner_name'),
                'prior_owner_human': data.get('prior_owner_human') # NEW
            },
            'year': data.get('year')
        }