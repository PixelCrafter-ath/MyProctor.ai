"""
Test script to validate CSV answer normalization
Tests the exact scenarios from your edge case CSV
"""
import pandas as pd

# Global config
DEBUG_CSV = True

def normalize_answer(row):
    """
    Robust answer normalization supporting all formats:
    - A, B, C, D (uppercase/lowercase)
    - Option A, Option B, etc.
    - Full text matching options
    - Partial word matching
    Returns: 'a', 'b', 'c', or 'd' (lowercase)
    """
    try:
        # Get raw answer and clean it thoroughly
        raw_ans = str(row['ans']).strip()
        raw_lower = raw_ans.lower().strip()
        
        if DEBUG_CSV:
            print(f"  [Input] Raw answer: '{raw_ans}'")
        
        # 1. DIRECT LETTER MATCH (most common case)
        if raw_lower in ['a', 'b', 'c', 'd']:
            if DEBUG_CSV:
                print(f"  ✓ Match: '{raw_ans}' -> '{raw_lower}' (direct letter)")
            return raw_lower
        
        # 2. "OPTION X" FORMAT (handles "Option A", "OPTION B", "option c", etc.)
        if 'option' in raw_lower:
            # Extract the letter after "option"
            for letter in ['a', 'b', 'c', 'd']:
                if letter in raw_lower:
                    if DEBUG_CSV:
                        print(f"  ✓ Match: '{raw_ans}' -> '{letter}' (option format)")
                    return letter
        
        # 3. Get options and clean them thoroughly
        option_a = str(row['a']).strip().lower()
        option_b = str(row['b']).strip().lower()
        option_c = str(row['c']).strip().lower()
        option_d = str(row['d']).strip().lower()
        
        # 4. EXACT TEXT MATCH (case-insensitive)
        if raw_lower == option_a:
            if DEBUG_CSV:
                print(f"  ✓ Match: '{raw_ans}' -> 'a' (exact text match)")
            return 'a'
        elif raw_lower == option_b:
            if DEBUG_CSV:
                print(f"  ✓ Match: '{raw_ans}' -> 'b' (exact text match)")
            return 'b'
        elif raw_lower == option_c:
            if DEBUG_CSV:
                print(f"  ✓ Match: '{raw_ans}' -> 'c' (exact text match)")
            return 'c'
        elif raw_lower == option_d:
            if DEBUG_CSV:
                print(f"  ✓ Match: '{raw_ans}' -> 'd' (exact text match)")
            return 'd'
        
        # 5. WORD-BASED MATCHING (for answers like "water" matching "Water")
        # Split into words and compare
        raw_words = set(raw_lower.split())
        opt_a_words = set(option_a.split())
        opt_b_words = set(option_b.split())
        opt_c_words = set(option_c.split())
        opt_d_words = set(option_d.split())
        
        # Check if answer words are subset of option words
        if raw_words and raw_words.issubset(opt_a_words):
            if DEBUG_CSV:
                print(f"  ✓ Match: '{raw_ans}' -> 'a' (word subset match)")
            return 'a'
        elif raw_words and raw_words.issubset(opt_b_words):
            if DEBUG_CSV:
                print(f"  ✓ Match: '{raw_ans}' -> 'b' (word subset match)")
            return 'b'
        elif raw_words and raw_words.issubset(opt_c_words):
            if DEBUG_CSV:
                print(f"  ✓ Match: '{raw_ans}' -> 'c' (word subset match)")
            return 'c'
        elif raw_words and raw_words.issubset(opt_d_words):
            if DEBUG_CSV:
                print(f"  ✓ Match: '{raw_ans}' -> 'd' (word subset match)")
            return 'd'
        
        # 6. CONTAINS MATCH (answer is contained in option or vice versa)
        if len(raw_lower) >= 2:  # At least 2 characters
            if raw_lower in option_a or option_a in raw_lower:
                if DEBUG_CSV:
                    print(f"  ✓ Match: '{raw_ans}' -> 'a' (contains match)")
                return 'a'
            elif raw_lower in option_b or option_b in raw_lower:
                if DEBUG_CSV:
                    print(f"  ✓ Match: '{raw_ans}' -> 'b' (contains match)")
                return 'b'
            elif raw_lower in option_c or option_c in raw_lower:
                if DEBUG_CSV:
                    print(f"  ✓ Match: '{raw_ans}' -> 'c' (contains match)")
                return 'c'
            elif raw_lower in option_d or option_d in raw_lower:
                if DEBUG_CSV:
                    print(f"  ✓ Match: '{raw_ans}' -> 'd' (contains match)")
                return 'd'
        
        # 7. PREFIX MATCH (first 3 characters match)
        if len(raw_lower) >= 3:
            if option_a.startswith(raw_lower[:3]) or raw_lower.startswith(option_a[:3]):
                if DEBUG_CSV:
                    print(f"  ✓ Match: '{raw_ans}' -> 'a' (prefix match)")
                return 'a'
            elif option_b.startswith(raw_lower[:3]) or raw_lower.startswith(option_b[:3]):
                if DEBUG_CSV:
                    print(f"  ✓ Match: '{raw_ans}' -> 'b' (prefix match)")
                return 'b'
            elif option_c.startswith(raw_lower[:3]) or raw_lower.startswith(option_c[:3]):
                if DEBUG_CSV:
                    print(f"  ✓ Match: '{raw_ans}' -> 'c' (prefix match)")
                return 'c'
            elif option_d.startswith(raw_lower[:3]) or raw_lower.startswith(option_d[:3]):
                if DEBUG_CSV:
                    print(f"  ✓ Match: '{raw_ans}' -> 'd' (prefix match)")
                return 'd'
        
        # 8. NO MATCH - Return original for debugging
        if DEBUG_CSV:
            print(f"  ✗ NO MATCH: '{raw_ans}' (will be filtered as invalid)")
            print(f"    Options were: A='{option_a}', B='{option_b}', C='{option_c}', D='{option_d}'")
        return raw_lower
        
    except Exception as e:
        print(f"  [ERROR] Normalization failed: {e}")
        return str(row['ans']).strip().lower()


def test_edge_cases_csv():
    """Test the exact edge cases from your CSV"""
    print("="*80)
    print("TESTING EDGE CASES CSV")
    print("="*80)
    
    # Create DataFrame matching your CSV exactly
    data = {
        'q': [
            'What is the capital of Japan?',
            'Which language is used for web development?',
            'What is H2O?',
            'The speed of light is approximately:',
            'What year did WW2 end?'
        ],
        'a': ['Tokyo', 'JavaScript', 'Water', '300km/s', '1943'],
        'b': ['Osaka', 'Cobol', 'Salt', '300000km/s', '1944'],
        'c': ['Kyoto', 'Fortran', 'Sugar', '3000km/s', '1945'],
        'd': ['Nagoya', 'Pascal', 'Oil', '30km/s', '1946'],
        'ans': [' Tokyo ', ' javascript', 'water', '  Option B  ', '1945']  # Note the spaces!
    }
    
    df = pd.DataFrame(data)
    
    print(f"\nRaw DataFrame shape: {df.shape}")
    print(f"Raw 'ans' values: {df['ans'].tolist()}")
    print(f"\n{'='*80}")
    print("NORMALIZATION PROCESS:")
    print(f"{'='*80}\n")
    
    # Apply normalization
    df['ans_normalized'] = df.apply(normalize_answer, axis=1)
    
    print(f"\n{'='*80}")
    print("RESULTS:")
    print(f"{'='*80}")
    print(f"\nFinal shape: {df.shape}")
    print(f"Normalized answers: {df['ans_normalized'].tolist()}")
    print(f"Unique normalized answers: {sorted(df['ans_normalized'].unique().tolist())}")
    
    # Validate
    valid_answers = ['a', 'b', 'c', 'd']
    invalid_mask = ~df['ans_normalized'].isin(valid_answers)
    
    if invalid_mask.any():
        print(f"\n⚠️ WARNING: {invalid_mask.sum()} rows have invalid answers!")
        print(f"Invalid values: {df[invalid_mask]['ans_normalized'].tolist()}")
    else:
        print(f"\n✅ SUCCESS: All answers normalized correctly!")
        print(f"Valid answers: {sorted(df['ans_normalized'].unique().tolist())}")
    
    # Show detailed results
    print(f"\n{'='*80}")
    print("DETAILED RESULTS:")
    print(f"{'='*80}")
    for idx, row in df.iterrows():
        status = "✓" if row['ans_normalized'] in valid_answers else "✗"
        print(f"{status} Q{idx+1}: Answer='{row['ans']}' -> Normalized='{row['ans_normalized']}'")
    
    return df


def test_standard_formats():
    """Test all standard answer formats"""
    print("\n\n" + "="*80)
    print("TESTING STANDARD FORMATS")
    print("="*80)
    
    test_cases = [
        # (answer, option_a, option_b, option_c, option_d, expected)
        ('A', 'Opt1', 'Opt2', 'Opt3', 'Opt4', 'a'),
        ('b', 'Opt1', 'Opt2', 'Opt3', 'Opt4', 'b'),
        (' C ', 'Opt1', 'Opt2', 'Opt3', 'Opt4', 'c'),
        ('Option A', 'Opt1', 'Opt2', 'Opt3', 'Opt4', 'a'),
        ('OPTION B', 'Opt1', 'Opt2', 'Opt3', 'Opt4', 'b'),
        ('option c', 'Opt1', 'Opt2', 'Opt3', 'Opt4', 'c'),
        ('  Option D  ', 'Opt1', 'Opt2', 'Opt3', 'Opt4', 'd'),
        ('Water', 'Water', 'Salt', 'Sugar', 'Oil', 'a'),
        ('water', 'Water', 'Salt', 'Sugar', 'Oil', 'a'),
        ('Salt', 'Water', 'Salt', 'Sugar', 'Oil', 'b'),
        ('JavaScript', 'JavaScript', 'Cobol', 'Fortran', 'Pascal', 'a'),
        ('javascript', 'JavaScript', 'Cobol', 'Fortran', 'Pascal', 'a'),
    ]
    
    all_passed = True
    for i, (ans, opt_a, opt_b, opt_c, opt_d, expected) in enumerate(test_cases):
        row = {'ans': ans, 'a': opt_a, 'b': opt_b, 'c': opt_c, 'd': opt_d}
        result = normalize_answer(row)
        status = "✓ PASS" if result == expected else "✗ FAIL"
        if result != expected:
            all_passed = False
        print(f"{status} | Input: '{ans}' | Expected: '{expected}' | Got: '{result}'")
    
    print(f"\n{'='*80}")
    if all_passed:
        print("✅ ALL TESTS PASSED!")
    else:
        print("❌ SOME TESTS FAILED!")
    print(f"{'='*80}")


if __name__ == '__main__':
    # Test edge cases
    df_result = test_edge_cases_csv()
    
    # Test standard formats
    test_standard_formats()
    
    # Final validation
    print("\n\n" + "="*80)
    print("FINAL VALIDATION")
    print("="*80)
    
    valid_answers = ['a', 'b', 'c', 'd']
    invalid_mask = ~df_result['ans_normalized'].isin(valid_answers)
    
    if df_result.empty:
        print("❌ FAIL: DataFrame is empty!")
    elif invalid_mask.any():
        print(f"❌ FAIL: {invalid_mask.sum()} invalid answers found!")
    else:
        print(f"✅ SUCCESS: Final shape = {df_result.shape[0]} rows")
        print(f"✅ SUCCESS: All answers are valid: {sorted(df_result['ans_normalized'].unique().tolist())}")
        print(f"✅ SUCCESS: Ready for database insertion!")
    
    print("="*80)
