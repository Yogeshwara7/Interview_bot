#!/usr/bin/env python3
"""
Test the updated question generation
"""
from app.services.question_gen import generate_question

def test_question_length():
    print("🧪 Testing Short Question Generation...")
    
    roles = ["React Developer", "Python Developer", "Node.js Developer"]
    
    for role in roles:
        print(f"\n📝 Testing {role}:")
        
        # Test first question
        try:
            question = generate_question(role, difficulty="medium")
            word_count = len(question.split())
            print(f"   Q1: {question}")
            print(f"   Words: {word_count} {'✅' if word_count <= 20 else '❌ Too long!'}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    print("\n🎯 Goal: Keep questions under 20 words for better user experience")

if __name__ == "__main__":
    test_question_length()