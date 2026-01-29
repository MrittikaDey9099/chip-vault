# payment/sslcommerz.py
import requests
import json
from django.conf import settings
from django.urls import reverse

class SSLCommerzPayment:
    """SSLCommerz payment integration for The Chip Vault"""
    
    def __init__(self, store_id=None, store_pass=None, is_sandbox=True):
        self.store_id = store_id or getattr(settings, 'SSLCOMMERZ_STORE_ID', 'testbox')
        self.store_pass = store_pass or getattr(settings, 'SSLCOMMERZ_STORE_PASSWORD', 'qwerty')
        self.is_sandbox = is_sandbox
        
        if self.is_sandbox:
            self.base_url = "https://sandbox.sslcommerz.com"
        else:
            self.base_url = "https://securepay.sslcommerz.com"
    
    def create_payment_session(self, order_data):
        """
        Create SSLCommerz payment session
        
        Args:
            order_data (dict): Contains order information
            
        Returns:
            dict: Response from SSLCommerz
        """
        url = f"{self.base_url}/gwprocess/v4/api.php"
        
        # Prepare the data
        data = {
            'store_id': self.store_id,
            'store_passwd': self.store_pass,
            'total_amount': order_data.get('total_amount', 0),
            'currency': order_data.get('currency', 'BDT'),
            'tran_id': order_data.get('tran_id', ''),
            'success_url': order_data.get('success_url', ''),
            'fail_url': order_data.get('fail_url', ''),
            'cancel_url': order_data.get('cancel_url', ''),
            'ipn_url': order_data.get('ipn_url', ''),
            'cus_name': order_data.get('cus_name', ''),
            'cus_email': order_data.get('cus_email', ''),
            'cus_add1': order_data.get('cus_add1', ''),
            'cus_add2': order_data.get('cus_add2', ''),
            'cus_city': order_data.get('cus_city', ''),
            'cus_state': order_data.get('cus_state', ''),
            'cus_postcode': order_data.get('cus_postcode', ''),
            'cus_country': order_data.get('cus_country', ''),
            'cus_phone': order_data.get('cus_phone', ''),
            'cus_fax': order_data.get('cus_fax', ''),
            'shipping_method': order_data.get('shipping_method', 'NO'),
            'num_of_item': order_data.get('num_of_item', 1),
            'product_name': order_data.get('product_name', ''),
            'product_category': order_data.get('product_category', ''),
            'product_profile': order_data.get('product_profile', 'general'),
            'value_a': order_data.get('order_id', ''),
            'value_b': order_data.get('user_id', ''),
            'value_c': order_data.get('customer_email', ''),
            'value_d': order_data.get('customer_phone', ''),
        }
        
        try:
            response = requests.post(url, data=data, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"SSLCommerz API Error: {e}")
            return {
                'status': 'FAILED',
                'failedreason': str(e)
            }
    
    def validate_ipn(self, post_data):
        """Validate Instant Payment Notification"""
        url = f"{self.base_url}/validator/api/validationserverAPI.php"
        
        try:
            response = requests.get(url, params=post_data, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"IPN Validation Error: {e}")
            return {'status': 'INVALID_REQUEST'}
    
    def transaction_query(self, tran_id):
        """Query transaction status by transaction ID"""
        url = f"{self.base_url}/validator/api/merchantTransIDvalidationAPI.php"
        
        params = {
            'store_id': self.store_id,
            'store_passwd': self.store_pass,
            'tran_id': tran_id,
            'format': 'json'
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Transaction Query Error: {e}")
            return {'status': 'INVALID_REQUEST'}
    
    def get_payment_status(self, sessionkey):
        """Get payment status by session key"""
        url = f"{self.base_url}/validator/api/merchantTransIDvalidationAPI.php"
        
        params = {
            'store_id': self.store_id,
            'store_passwd': self.store_pass,
            'sessionkey': sessionkey,
            'format': 'json'
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Payment Status Error: {e}")
            return {'status': 'INVALID_REQUEST'}

# Helper function to create SSLCommerz instance
def get_sslcommerz():
    """Get SSLCommerz instance with settings"""
    return SSLCommerzPayment(
        store_id=getattr(settings, 'SSLCOMMERZ_STORE_ID', 'testbox'),
        store_pass=getattr(settings, 'SSLCOMMERZ_STORE_PASSWORD', 'qwerty'),
        is_sandbox=getattr(settings, 'SSLCOMMERZ_IS_SANDBOX', True)
    )