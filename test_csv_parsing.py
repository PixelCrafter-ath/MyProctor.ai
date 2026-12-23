"""
Test script to verify CSV parsing with various answer formats.
This script tests the normalize_answer function logic without needing the full Flask app.
"""

import pandas as pd
import sys

def normalize_answer(row):
    """Normalize answer to a, b, c, or d format"""
    raw_ans = str(row['ans']).strip().lower()
    
    # Direct mapping for simple cases
    if raw_ans in ['a', 'b', 'c', 'd']:
        return raw_ans
    
    # Handle "option x" format
    if raw_ans.startswith('option'):
        if 'a' in raw_ans:
            return 'a'
        elif 'b' in raw_ans:
            return 'b'
        elif 'c' in raw_ans:
            return 'c'
        elif 'd' in raw_ans:
            return 'd'
    
    # Handle full text answers by matching with options
    option_a = str(row['a']).strip().lower()
    option_b = str(row['b']).strip().lower()
    option_c = str(row['c']).strip().lower()
    option_d = str(row['d']).strip().lower()
    
    if raw_ans == option_a:
        return 'a'
    elif raw_ans == option_b:
        return 'b'
    elif raw_ans == option_c:
        return 'c'
    elif raw_ans == option_d:
        return 'd'
    
    # Handle partial matches (first few characters)
    if len(raw_ans) > 0:
        if option_a.startswith(raw_ans) or raw_ans.startswith(option_a[:3]):
            return 'a'
        elif option_b.startswith(raw_ans) or raw_ans.startswith(option_b[:3]):
            return 'b'
        elif option_c.startswith(raw_ans) or raw_ans.startswith(option_c[:3]):
            return 'c'
        elif option_d.startswith(raw_ans) or raw_ans.startswith(option_d[:3]):
            return 'd'
    
    # If nothing matches, return original (will be filtered later)
    return raw_ans

def test_csv_parsing():
    """Test various CSV answer formats"""
    
    print("=" * 80)
    print("TESTING CSV PARSING WITH VARIOUS ANSWER FORMATS")
    print("=" * 80)
    
    # Test Case 1: Mixed formats
    test_data_1 = {
        'Question': ['Q1', 'Q2', 'Q3', 'Q4', 'Q5', 'Q6', 'Q7', 'Q8'],
        'Option A': ['Paris', 'London', 'Berlin', 'Madrid', 'Rome', 'Vienna', 'Prague', 'Athens'],
        'Option B': ['London', 'Paris', 'Madrid', 'Berlin', 'Vienna', 'Rome', 'Athens', 'Prague'],
        'Option C': ['Berlin', 'Madrid', 'Paris', 'London', 'Prague', 'Athens', 'Rome', 'Vienna'],
        'Option D': ['Madrid', 'Berlin', 'London', 'Paris', 'Athens', 'Prague', 'Vienna', 'Rome'],
        'Correct Answer': ['A', 'b', 'Option C', 'option d', 'rome', '  B  ', 'Option A', 'rome']
    }
    
    print("\nTest Case 1: Mixed answer formats")
    print("-" * 80)
    df1 = pd.DataFrame(test_data_1)
    print(f"Raw 'Correct Answer' values: {df1['Correct Answer'].tolist()}")
    
    df1 = df1.rename(columns={
        'Question': 'q',
        'Option A': 'a',
        'Option B': 'b',
        'Option C': 'c',
        'Option D': 'd',
        'Correct Answer': 'ans'
    })
    
    # Apply normalization
    df1['ans'] = df1.apply(normalize_answer, axis=1)
    
    print(f"Normalized 'ans' values: {df1['ans'].tolist()}")
    
    # Validate
    valid_answers = ['a', 'b', 'c', 'd']
    valid_mask = df1['ans'].isin(valid_answers)
    valid_count = valid_mask.sum()
    invalid_count = (~valid_mask).sum()
    
    print(f"✓ Valid rows: {valid_count}/{len(df1)}")
    if invalid_count > 0:
        print(f"✗ Invalid rows: {invalid_count}")
        print(f"  Invalid values: {df1[~valid_mask]['ans'].tolist()}")
    else:
        print("✓ All rows successfully normalized!")
    
    # Test Case 2: Edge cases with spaces and case variations
    test_data_2 = {
        'Question': ['Q1', 'Q2', 'Q3', 'Q4'],
        'Option A': ['Apple', 'Banana', 'Cherry', 'Date'],
        'Option B': ['Orange', 'Grape', 'Lemon', 'Fig'],
        'Option C': ['Pear', 'Melon', 'Lime', 'Kiwi'],
        'Option D': ['Peach', 'Berry', 'Plum', 'Mango'],
        'Correct Answer': [' a ', 'OPTION B', 'Option c', 'D']
    }
    
    print("\n\nTest Case 2: Spaces and case variations")
    print("-" * 80)
    df2 = pd.DataFrame(test_data_2)
    print(f"Raw 'Correct Answer' values: {df2['Correct Answer'].tolist()}")
    
    df2 = df2.rename(columns={
        'Question': 'q',
        'Option A': 'a',
        'Option B': 'b',
        'Option C': 'c',
        'Option D': 'd',
        'Correct Answer': 'ans'
    })
    
    df2['ans'] = df2.apply(normalize_answer, axis=1)
    
    print(f"Normalized 'ans' values: {df2['ans'].tolist()}")
    
    valid_mask = df2['ans'].isin(valid_answers)
    valid_count = valid_mask.sum()
    print(f"✓ Valid rows: {valid_count}/{len(df2)}")
    if valid_count == len(df2):
        print("✓ All edge cases handled correctly!")
    
    # Test Case 3: Full text answers
    test_data_3 = {
        'Question': ['Q1', 'Q2'],
        'Option A': ['The capital of France is Paris', 'Python is a programming language'],
        'Option B': ['The capital of France is London', 'Python is a snake'],
        'Option C': ['The capital of France is Berlin', 'Python is a car brand'],
        'Option D': ['The capital of France is Madrid', 'Python is a fruit'],
        'Correct Answer': ['The capital of France is Paris', 'Python is a programming language']
    }
    
    print("\n\nTest Case 3: Full text answers matching options")
    print("-" * 80)
    df3 = pd.DataFrame(test_data_3)
    print(f"Raw 'Correct Answer' values: {df3['Correct Answer'].tolist()}")
    
    df3 = df3.rename(columns={
        'Question': 'q',
        'Option A': 'a',
        'Option B': 'b',
        'Option C': 'c',
        'Option D': 'd',
        'Correct Answer': 'ans'
    })
    
    df3['ans'] = df3.apply(normalize_answer, axis=1)
    
    print(f"Normalized 'ans' values: {df3['ans'].tolist()}")
    
    valid_mask = df3['ans'].isin(valid_answers)
    valid_count = valid_mask.sum()
    print(f"✓ Valid rows: {valid_count}/{len(df3)}")
    if valid_count == len(df3):
        print("✓ Full text matching works correctly!")
    
    # Test Case 4: Invalid answers (should be filtered)
    test_data_4 = {
        'Question': ['Q1', 'Q2', 'Q3', 'Q4'],
        'Option A': ['Test1', 'Test2', 'Test3', 'Test4'],
        'Option B': ['Opt1', 'Opt2', 'Opt3', 'Opt4'],
        'Option C': ['Choice1', 'Choice2', 'Choice3', 'Choice4'],
        'Option D': ['Answer1', 'Answer2', 'Answer3', 'Answer4'],
        'Correct Answer': ['A', 'E', 'XYZ', '']  # E, XYZ, and empty should be invalid
    }
    
    print("\n\nTest Case 4: Invalid answers (should be filtered)")
    print("-" * 80)
    df4 = pd.DataFrame(test_data_4)
    print(f"Raw 'Correct Answer' values: {df4['Correct Answer'].tolist()}")
    
    df4 = df4.rename(columns={
        'Question': 'q',
        'Option A': 'a',
        'Option B': 'b',
        'Option C': 'c',
        'Option D': 'd',
        'Correct Answer': 'ans'
    })
    
    df4['ans'] = df4.apply(normalize_answer, axis=1)
    
    print(f"Normalized 'ans' values: {df4['ans'].tolist()}")
    
    valid_mask = df4['ans'].isin(valid_answers)
    valid_count = valid_mask.sum()
    invalid_count = (~valid_mask).sum()
    
    print(f"✓ Valid rows: {valid_count}/{len(df4)}")
    print(f"✗ Invalid rows: {invalid_count} (correctly identified)")
    print(f"  Invalid values: {df4[~valid_mask]['ans'].tolist()}")
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    all_tests_passed = (
        len(df1[df1['ans'].isin(valid_answers)]) == len(df1) and 
        len(df2[df2['ans'].isin(valid_answers)]) == len(df2) and 
        len(df3[df3['ans'].isin(valid_answers)]) == len(df3) and
        len(df4[df4['ans'].isin(valid_answers)]) == 1  # Only 1 valid in test 4
    )
    
    if all_tests_passed:
        print("✓ ALL TESTS PASSED!")
        print("✓ CSV parsing correctly handles:")
        print("  - Uppercase answers (A, B, C, D)")
        print("  - Lowercase answers (a, b, c, d)")
        print("  - 'Option X' format")
        print("  - Full text answers matching options")
        print("  - Extra spaces")
        print("  - Mixed case")
        print("  - Invalid answer detection")
        return True
    else:
        print("✗ SOME TESTS FAILED")
        return False

if __name__ == '__main__':
    success = test_csv_parsing()
    sys.exit(0 if success else 1)
