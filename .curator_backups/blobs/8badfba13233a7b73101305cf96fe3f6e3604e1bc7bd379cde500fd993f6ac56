#!/usr/bin/env python3
"""
Verify rendered viewport screenshot contains required flat color fields.
Usage: python3 check_color_fields.py <screenshot_path> <expected_colors_json>

expected_colors_json format:
{
  "paper": {"rgb": [239, 242, 216], "tolerance": 12, "min_ratio": 0.25},
  "terrain": {"rgb": [188, 93, 46], "tolerance": 12, "min_ratio": 0.08}
}
"""
import sys
import json
from pathlib import Path
from PIL import Image

def verify_color_fields(image_path, spec):
    im = Image.open(image_path).convert('RGB')
    w, h = im.size
    total_pixels = w * h
    
    # Count pixels matching each field within tolerance
    counts = {name: 0 for name in spec}
    for pixel in im.getdata():
        for name, config in spec.items():
            target = config["rgb"]
            tol = config.get("tolerance", 12)
            if max(abs(a - b) for a, b in zip(pixel, target)) <= tol:
                counts[name] += 1
                break  # don't double count
                
    ratios = {name: round(count / total_pixels, 4) for name, count in counts.items()}
    failures = {}
    for name, config in spec.items():
        min_r = config.get("min_ratio", 0.05)
        if ratios[name] < min_r:
            failures[name] = {"actual_ratio": ratios[name], "expected_min": min_r}
            
    result = {
        "image": str(image_path),
        "total_pixels": total_pixels,
        "ratios": ratios,
        "pass": len(failures) == 0,
        "failures": failures
    }
    return result

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 check_color_fields.py <screenshot.png> <spec.json>")
        sys.exit(1)
        
    img_p = Path(sys.argv[1])
    spec_p = Path(sys.argv[2])
    spec_data = json.loads(spec_p.read_text()) if spec_p.exists() else json.loads(sys.argv[2])
    
    res = verify_color_fields(img_p, spec_data)
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["pass"] else 1)
