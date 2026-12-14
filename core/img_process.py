import cv2
import numpy as np

def get_angle(img1, img2):
    """Calculates angle between two images"""
    orb = cv2.ORB_create()
    kp1, des1 = orb.detectAndCompute(img1, None)
    kp2, des2 = orb.detectAndCompute(img2, None)

    if des1 is None or des2 is None:
        print("--ERR: get_angle des1 or des2 is None")
        return float('nan')

    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    matches = bf.match(des1, des2)
    matches = sorted(matches, key=lambda x: x.distance)
    matches = matches[:50]
    if not matches:
        print("--ERR: get_angle matches is False")
        return float('nan')

    src_pts = np.float32([kp1[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
    dst_pts = np.float32([kp2[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)

    M, _ = cv2.estimateAffinePartial2D(src_pts, dst_pts)
    if M is None:
        print("--ERR: get_angle M is None")
        return float('nan')

    return float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))

#-------------------------------------------------------------------------
# Contours operations
#-------------------------------------------------------------------------

def extract_build_context_objects(bgr_img, bin_threshold, min_ext_contour_length):
    """Special function for calculating ImgContext params"""
    if bgr_img.ndim == 2:
        gray_img = bgr_img
    else: 
        gray_img = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2GRAY)

    _, bin_img = cv2.threshold(gray_img, bin_threshold, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(bin_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filtered_contours = [
        cnt for cnt in contours
        if cv2.arcLength(cnt, True) >= min_ext_contour_length
    ]
    if not filtered_contours:
        return bin_img, None, None

    ext_contour = max(filtered_contours, key=lambda c: cv2.arcLength(c, True))
    center = cv2.minAreaRect(ext_contour)[0]
    return bin_img, ext_contour, center

