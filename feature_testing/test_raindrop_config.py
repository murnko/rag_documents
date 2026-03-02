"""Quick test script to verify Raindrop API configuration."""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from config import settings
import requests

def test_raindrop_config():
    """Test if Raindrop API is configured correctly."""
    
    print("Testing Raindrop API Configuration...")
    print("=" * 50)
    
    # Check if API key is set
    if not settings.RAINDROP_API_KEY:
        print("❌ RAINDROP_API_KEY is not set in secrets.env")
        print("\nTo fix:")
        print("1. Go to https://app.raindrop.io/settings/integrations")
        print("2. Create a test token")
        print("3. Add to src/config/secrets.env:")
        print("   RAINDROP_API_KEY=your_token_here")
        return False
    
    print(f"✓ API key found (length: {len(settings.RAINDROP_API_KEY)})")
    
    # Test API connection
    try:
        url = "https://api.raindrop.io/rest/v1/user"
        headers = {
            "Authorization": f"Bearer {settings.RAINDROP_API_KEY}"
        }
        
        print("\nTesting API connection...")
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            user_data = response.json()
            print(f"✅ Successfully connected to Raindrop API!")
            print(f"   User: {user_data.get('user', {}).get('fullName', 'Unknown')}")
            print(f"   Email: {user_data.get('user', {}).get('email', 'Unknown')}")
            return True
        elif response.status_code == 401:
            print("❌ Authentication failed - Invalid API token")
            print("   Please check your RAINDROP_API_KEY in secrets.env")
            return False
        else:
            print(f"❌ API request failed with status code: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error connecting to Raindrop API: {e}")
        return False

if __name__ == "__main__":
    success = test_raindrop_config()
    sys.exit(0 if success else 1)
