"""
Test Script for Anti-Screenshot & Screen Recording Detection System
Run this to verify all components are properly installed and working.
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_database_columns():
    """Test if violation columns exist in proctoring_log table"""
    print("\n" + "="*60)
    print("TEST 1: Database Schema Verification")
    print("="*60)
    
    try:
        import MySQLdb
        
        # Database connection
        db = MySQLdb.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            passwd=os.getenv('MYSQL_PASSWORD', ''),
            db=os.getenv('MYSQL_DB', 'quizapp')
        )
        
        cur = db.cursor()
        cur.execute("DESCRIBE proctoring_log")
        columns = [row[0] for row in cur.fetchall()]
        
        if 'violation_type' in columns and 'violation_detail' in columns:
            print("✅ PASS: violation_type column exists")
            print("✅ PASS: violation_detail column exists")
            
            # Check column types
            cur.execute("SHOW COLUMNS FROM proctoring_log LIKE 'violation_type'")
            vtype = cur.fetchone()
            cur.execute("SHOW COLUMNS FROM proctoring_log LIKE 'violation_detail'")
            vdetail = cur.fetchone()
            
            print(f"   - violation_type: {vtype[1]}")
            print(f"   - violation_detail: {vdetail[1]}")
            
            cur.close()
            db.close()
            return True
        else:
            print("❌ FAIL: Missing violation columns")
            print(f"   Found columns: {columns}")
            print("\n💡 SOLUTION: Run DB/alter_proctoring_log_violations.sql")
            cur.close()
            db.close()
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False

def test_backend_route():
    """Test if /api/log_violation route exists in app.py"""
    print("\n" + "="*60)
    print("TEST 2: Backend Route Verification")
    print("="*60)
    
    try:
        with open('app.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        if "@app.route('/api/log_violation'" in content:
            print("✅ PASS: /api/log_violation route found in app.py")
            
            if "def log_violation():" in content:
                print("✅ PASS: log_violation() function defined")
            
            if "violation_type" in content and "violation_detail" in content:
                print("✅ PASS: Violation fields handled in route")
            
            return True
        else:
            print("❌ FAIL: /api/log_violation route not found")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False

def test_javascript_file():
    """Test if anti_screenshot.js exists and has all features"""
    print("\n" + "="*60)
    print("TEST 3: JavaScript File Verification")
    print("="*60)
    
    try:
        with open('static/anti_screenshot.js', 'r', encoding='utf-8') as f:
            content = f.read()
        
        checks = {
            'class AntiScreenshotProtection': 'Main class defined',
            'handleVisibilityChange': 'Visibility blur handler',
            'createCanvasWatermark': 'Canvas watermark feature',
            'handleKeyDown': 'Keyboard lockdown handler',
            'handleFullscreenChange': 'Fullscreen enforcement',
            'logViolation': 'Violation logging function',
            'printscreen_blocked': 'PrintScreen blocking',
            'tab_switch': 'Tab switch detection'
        }
        
        all_passed = True
        for check, description in checks.items():
            if check in content:
                print(f"✅ PASS: {description}")
            else:
                print(f"❌ FAIL: {description}")
                all_passed = False
        
        return all_passed
            
    except FileNotFoundError:
        print("❌ FAIL: static/anti_screenshot.js not found")
        return False
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False

def test_template_integration():
    """Test if exam templates include anti-screenshot system"""
    print("\n" + "="*60)
    print("TEST 4: Template Integration Verification")
    print("="*60)
    
    templates = [
        'templates/testquiz.html',
        'templates/testsubjective.html',
        'templates/testpractical.html'
    ]
    
    all_passed = True
    
    for template_path in templates:
        print(f"\nChecking {template_path}:")
        try:
            with open(template_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            checks = {
                'studentEmail': 'Student email variable',
                'exam-content': 'Exam content wrapper',
                'anti_screenshot.js': 'Anti-screenshot script inclusion',
                'AntiScreenshotProtection': 'Protection initialization'
            }
            
            template_passed = True
            for check, description in checks.items():
                if check in content:
                    print(f"  ✅ {description}")
                else:
                    print(f"  ❌ {description}")
                    template_passed = False
                    all_passed = False
            
            if template_passed:
                print(f"  ✅ {template_path} properly configured")
                
        except FileNotFoundError:
            print(f"  ❌ File not found: {template_path}")
            all_passed = False
    
    return all_passed

def test_sql_migration_file():
    """Test if SQL migration file exists"""
    print("\n" + "="*60)
    print("TEST 5: SQL Migration File Verification")
    print("="*60)
    
    try:
        with open('DB/alter_proctoring_log_violations.sql', 'r', encoding='utf-8') as f:
            content = f.read()
        
        if 'ALTER TABLE proctoring_log' in content:
            print("✅ PASS: SQL migration file exists")
            
            if 'violation_type' in content and 'violation_detail' in content:
                print("✅ PASS: Migration includes violation columns")
            
            return True
        else:
            print("❌ FAIL: Invalid migration file")
            return False
            
    except FileNotFoundError:
        print("❌ FAIL: DB/alter_proctoring_log_violations.sql not found")
        return False
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("\n" + "🔍"*30)
    print("ANTI-SCREENSHOT SYSTEM VERIFICATION")
    print("🔍"*30)
    
    results = {
        'Database Schema': test_database_columns(),
        'Backend Route': test_backend_route(),
        'JavaScript File': test_javascript_file(),
        'Template Integration': test_template_integration(),
        'SQL Migration File': test_sql_migration_file()
    }
    
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    passed_count = sum(1 for v in results.values() if v)
    total_count = len(results)
    
    print("\n" + "="*60)
    if passed_count == total_count:
        print(f"🎉 ALL TESTS PASSED ({passed_count}/{total_count})")
        print("✅ Anti-Screenshot System is properly installed!")
        print("\n📋 Next Steps:")
        print("1. Start Flask application: python app.py")
        print("2. Login as student and start an exam")
        print("3. Test each feature (tab switch, PrintScreen, etc.)")
        print("4. Check browser console for [AntiScreenshot] logs")
        print("5. Verify violations in proctoring_log table")
    else:
        print(f"⚠️  SOME TESTS FAILED ({passed_count}/{total_count} passed)")
        print("\n🔧 Required Actions:")
        
        if not results['Database Schema']:
            print("- Run: mysql -u root -p quizapp < DB/alter_proctoring_log_violations.sql")
        
        if not results['SQL Migration File']:
            print("- Restore DB/alter_proctoring_log_violations.sql file")
        
        if not results['JavaScript File']:
            print("- Restore static/anti_screenshot.js file")
        
        if not results['Backend Route']:
            print("- Check app.py for /api/log_violation route")
        
        if not results['Template Integration']:
            print("- Update exam templates with anti-screenshot wrapper")
    
    print("="*60 + "\n")
    
    return passed_count == total_count

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
