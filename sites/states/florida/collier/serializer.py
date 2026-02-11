class CollierSerializer:
    """Serialize Collier County excess proceeds data for backend"""
    
    def serialize(self, parsed_data):
        """
        Transform parsed data into backend-compatible format
        
        Args:
            parsed_data: Dictionary with 'items' and 'metadata' keys
            
        Returns:
            Dictionary formatted for backend API
        """
        items = parsed_data.get('items', [])
        metadata = parsed_data.get('metadata', {})
        
        # Transform each item to backend schema
        serialized_items = []
        for item in items:
            serialized_item = {
                'sale_date': item.get('sale_date', ''),
                'tda_number': item.get('tda_number', ''),
                'unclaimed_surplus': item.get('unclaimed_surplus', ''),
                'deadline_120_days': item.get('deadline_120_days', ''),
                'owner_and_address': item.get('owner_and_address', ''),
                'property_id': item.get('property_id', ''),
                'legal_description': item.get('legal_description', '')
            }
            serialized_items.append(serialized_item)
        
        # Return in backend-expected format
        return {
            'county': 'collier',
            'state': 'florida',
            'source': metadata.get('source', 'Collier County Clerk'),
            'items': serialized_items,
            'metadata': {
                'source': metadata.get('source', 'Collier County Clerk'),
                'county': metadata.get('county', 'collier'),
                'state': metadata.get('state', 'florida'),
                'total_records': metadata.get('total_records', len(serialized_items))
            }
        }