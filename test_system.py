#!/usr/bin/env python3
"""
Quick test script for GPT5 Video Translate system
"""
import subprocess
import time
import json
from pathlib import Path
import os

def test_backend():
    """Test if backend is running"""
    print("🔍 Testing backend connection...")
    try:
        # Try to import requests, if not available use basic http
        try:
            import requests
            r = requests.get('http://localhost:8000/health', timeout=5)
            if r.status_code == 200:
                print("✅ Backend API is running")
                return True
            else:
                print(f"❌ Backend returned status: {r.status_code}")
                return False
        except ImportError:
            # Use curl if requests not available
            result = subprocess.run(['curl', '-s', 'http://localhost:8000/health'], 
                                  capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and 'status' in result.stdout:
                print("✅ Backend API is running")
                return True
            else:
                print("❌ Backend not responding")
                return False
    except Exception as e:
        print(f"❌ Cannot connect to backend: {e}")
        return False

def run_selftest():
    """Run backend selftest"""
    print("\n🔧 Running system selftest...")
    try:
        import requests
        r = requests.get('http://localhost:8000/selftest', timeout=15)
        if r.status_code == 200:
            data = r.json()
            print(f"Overall: {data.get('overall', 'unknown')}")
            for test in data.get('tests', []):
                status_icon = '✅' if test['status'] == 'pass' else '❌'
                print(f"{status_icon} {test['name']}: {test['status']}")
                if test.get('detail'):
                    print(f"   └─ {test['detail']}")
            return data.get('overall') == 'pass'
        else:
            print(f"❌ Selftest failed with status: {r.status_code}")
            return False
    except Exception as e:
        print(f"❌ Selftest error: {e}")
        return False

def test_submit():
    """Test job submission with force_direct"""
    print("\n🚀 Testing job submission...")
    try:
        import requests
        data = {
            'url': 'https://www.learningcontainer.com/wp-content/uploads/2020/05/sample-mp4-file.mp4',
            'translation_backend': 'openrouter',
            'target_language': 'th',
            'force_direct': 'true'
        }
        r = requests.post('http://localhost:8000/submit', data=data, timeout=10)
        if r.status_code == 200:
            result = r.json()
            job_id = result.get('job_id')
            print(f"✅ Job submitted successfully: {job_id}")
            print(f"   Mode: {result.get('mode', 'unknown')}")
            
            # Check status
            time.sleep(2)
            r2 = requests.get(f'http://localhost:8000/status/{job_id}')
            if r2.status_code == 200:
                status = r2.json()
                print(f"   Status: {status.get('stage', 'unknown')} - {status.get('detail', '')}")
            return job_id
        else:
            print(f"❌ Submit failed: {r.status_code} - {r.text}")
            return None
    except Exception as e:
        print(f"❌ Submit error: {e}")
        return None

def main():
    print("🎬 GPT5 Video Translate System Test")
    print("=" * 50)
    
    # Test backend connection
    if not test_backend():
        print("\n💡 To start backend:")
        print("   Option 1: Double-click run_backend.bat")
        print("   Option 2: python -m gpt5_video_translate.web.app")
        return
    
    # Run selftest
    selftest_ok = run_selftest()
    if not selftest_ok:
        print("\n⚠️  Some system components may not work properly")
    
    # Test submission
    job_id = test_submit()
    
    print(f"\n📊 Test Summary:")
    print(f"   Backend: ✅")
    print(f"   Selftest: {'✅' if selftest_ok else '❌'}")
    print(f"   Submit: {'✅' if job_id else '❌'}")
    
    if job_id:
        print(f"\n🔍 Monitor job: http://localhost:8000/debug/job/{job_id}")
    
    print(f"\n🌐 Frontend: http://localhost:5173")
    print(f"🔧 Backend: http://localhost:8000")

if __name__ == '__main__':
    main()
