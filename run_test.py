#!/usr/bin/env python
"""
Safe test runner that ensures tests never touch production database
"""
import os
import sys

def main():
    # Set testing environment variable BEFORE importing anything
    os.environ['TESTING'] = 'True'
    os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
    
    # Verify we're not using production database
    if 'supabase' in os.getenv('host', '').lower():
        print("\n" + "="*70)
        print("??  WARNING: Production database detected!")
        print("="*70)
        response = input("Are you sure you want to run tests? Type 'yes' to continue: ")
        if response.lower() != 'yes':
            print("? Test run cancelled for safety")
            sys.exit(1)
    
    print("\n" + "="*70)
    print("? Running tests with IN-MEMORY database (safe mode)")
    print("="*70 + "\n")
    
    # Now import pytest and run tests
    import pytest
    
    # Run pytest with custom arguments
    exit_code = pytest.main([
        'tests/test_api.py',
        '-v',                    # Verbose
        '--tb=short',            # Shorter traceback
        '--disable-warnings',    # Hide warnings
        '-x',                    # Stop on first failure (optional)
    ])
    
    sys.exit(exit_code)


if __name__ == '__main__':
    main()