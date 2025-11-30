import google.generativeai as genai
try:
    print(f"GenerationConfig.MediaResolution: {genai.types.GenerationConfig.MediaResolution}")
except AttributeError:
    print("MediaResolution not found in GenerationConfig")

try:
    print(f"types.MediaResolution: {genai.types.MediaResolution}")
except AttributeError:
    print("MediaResolution not found in types")
