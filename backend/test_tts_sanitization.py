#!/usr/bin/env python3
"""
Test script for TTS text sanitization.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.services.text_to_speech import sanitize_text_for_tts

def test_sanitization():
    """Test various text sanitization scenarios."""
    
    test_cases = [
        # Markdown formatting
        ("What is `const` in JavaScript?", "What is constant in JavaScript?"),
        ("Explain **async/await** in Python", "Explain async/await in Python?"),
        ("How does `Array.map()` work?", "How does Array.map() work?"),
        
        # Code blocks
        ("```javascript\nconst x = 5;\n```\nWhat does this do?", "What does this do?"),
        
        # Symbols
        ("What is === vs == in JavaScript?", "What is  equals  vs  equals  in JavaScript?"),
        ("Explain the && operator", "Explain the  and  operator?"),
        ("What does => mean?", "What does  arrow  mean?"),
        
        # Headers
        ("## Question 1\nWhat is React?", "What is React?"),
        
        # Links
        ("Check [this link](https://example.com) for more info", "Check this link for more info?"),
        
        # Mixed formatting
        ("What is `const` **variable** in ```javascript```?", "What is constant variable in ?"),
    ]
    
    print("🧹 Testing TTS Text Sanitization")
    print("=" * 50)
    
    for i, (input_text, expected) in enumerate(test_cases, 1):
        result = sanitize_text_for_tts(input_text)
        status = "✅" if result.strip() else "❌"
        
        print(f"\nTest {i}: {status}")
        print(f"Input:    '{input_text}'")
        print(f"Output:   '{result}'")
        if expected:
            print(f"Expected: '{expected}'")
            match = "✅ MATCH" if result.strip() == expected.strip() else "❌ DIFFERENT"
            print(f"Status:   {match}")
    
    print("\n" + "=" * 50)
    print("✅ Sanitization tests completed!")

if __name__ == "__main__":
    test_sanitization()