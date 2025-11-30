def get_next_difficulty(current_difficulty: str, score: int) -> str:
    """
    Determines the next difficulty based on the score (0-10).
    """
    levels = ["easy", "medium", "hard"]
    
    try:
        current_idx = levels.index(current_difficulty)
    except ValueError:
        current_idx = 1 # Default to medium
        
    if score >= 8:
        # Increase difficulty if possible
        next_idx = min(current_idx + 1, len(levels) - 1)
    elif score <= 4:
        # Decrease difficulty if possible
        next_idx = max(current_idx - 1, 0)
    else:
        # Maintain difficulty
        next_idx = current_idx
        
    return levels[next_idx]
