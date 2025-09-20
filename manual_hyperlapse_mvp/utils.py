import os
from PIL import Image, ImageEnhance
import numpy as np
import cv2
import rawpy
import imageio
from tqdm import tqdm

def load_image(path):
    ext = path.rsplit(".",1)[1].lower()
    if ext == "dng":
        try:
            raw = rawpy.imread(path)
            rgb = raw.postprocess(no_auto_bright=True, use_camera_wb=True, output_bps=8)
            img = Image.fromarray(rgb)
            return img
        except Exception as e:
            print("raw read failed:", e)
            return None
    else:
        try:
            img = Image.open(path).convert("RGB")
            return img
        except Exception as e:
            print("read failed:", e)
            return None

def variance_of_laplacian(np_img):
    gray = cv2.cvtColor(np_img, cv2.COLOR_RGB2GRAY)
    return cv2.Laplacian(gray, cv2.CV_64F).var()

def estimate_translation(a,b):
    # use feature matching (ORB) to estimate median translation vector magnitude
    try:
        a_gray = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
        b_gray = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY)
        orb = cv2.ORB_create(500)
        kp1, des1 = orb.detectAndCompute(a_gray, None)
        kp2, des2 = orb.detectAndCompute(b_gray, None)
        if des1 is None or des2 is None:
            return 0.0
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        matches = bf.match(des1, des2)
        if not matches:
            return 0.0
        # compute displacement vectors
        dists = []
        for m in matches:
            (x1,y1) = kp1[m.queryIdx].pt
            (x2,y2) = kp2[m.trainIdx].pt
            d = ((x2-x1)**2 + (y2-y1)**2)**0.5
            dists.append(d)
        return float(np.median(dists))
    except Exception as e:
        print("translation estimate failed:", e)
        return 0.0

def enhance_image(pil_img):
    # basic auto-level exposure and contrast adjustments
    try:
        img = pil_img
        # auto-level via histogram stretch (simple)
        np_img = np.array(img).astype(np.float32)
        for c in range(3):
            lo, hi = np.percentile(np_img[:,:,c], (1,99))
            if hi-lo > 1:
                np_img[:,:,c] = (np.clip(np_img[:,:,c], lo, hi) - lo) / (hi-lo) * 255.0
        np_img = np.clip(np_img,0,255).astype(np.uint8)
        img = Image.fromarray(np_img)
        # slight contrast and sharpness
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(1.1)
        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(1.05)
        # convert back to numpy
        np_img = np.array(img)
        # denoise lightly
        np_img = cv2.fastNlMeansDenoisingColored(np_img, None, 3,3,7,21)
        return Image.fromarray(np_img)
    except Exception as e:
        print("enhance failed:", e)
        return pil_img

def process_images_build_hyperlapse(input_paths, output_folder, focus_thresh=100.0, motion_thresh=30.0, fps=24):
    # Load images, filter out-of-focus and shaky frames, apply simple edits, write video
    imgs = []
    for p in input_paths:
        im = load_image(p)
        if im is None:
            continue
        imgs.append((p, im))
    if not imgs:
        print("no images loaded")
        return None
    # Evaluate focus using variance of Laplacian
    results = []
    prev_np = None
    for (p, pil) in imgs:
        np_img = np.array(pil)
        focus_score = variance_of_laplacian(np_img)
        motion_score = 0.0
        if prev_np is not None:
            motion_score = estimate_translation(prev_np, np_img)
        results.append({"path":p, "pil":pil, "focus":focus_score, "motion":motion_score})
        prev_np = np_img
    # Filter logic: keep frames with focus >= focus_thresh and motion <= motion_thresh
    kept = []
    for r in results:
        if r["focus"] >= focus_thresh and r["motion"] <= motion_thresh:
            kept.append(r)
    # If too few kept, relax thresholds progressively
    if len(kept) < max(3, int(len(results)*0.5)):
        # relax
        for r in results:
            if r not in kept:
                kept.append(r)
    # Sort by original order (already)
    kept_sorted = kept
    # Enhance images and prepare frames
    frames = []
    for r in kept_sorted:
        enhanced = enhance_image(r["pil"])
        frames.append(np.array(enhanced))
    # Build video using imageio
    out_name = "hyperlapse_output.mp4"
    out_path = os.path.join(output_folder, out_name)
    try:
        imageio.mimwrite(out_path, frames, fps=fps, macro_block_size=1)
        return out_name  # return relative filename for download route
    except Exception as e:
        print("video write failed:", e)
        return None
