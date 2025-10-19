import cv2
import numpy as np

# --- Configuration ---
IMAGE_PATH = "image.png"
COORDINATES_FILE = "slot_coordinates.txt"
WINDOW_NAME = "Parking Area Selector"

points = []
parking_lot_count = 0

# --- Mouse Callback Function ---
def mouse_callback(event, x, y, flags, param):
    """Appends the (x, y) coordinates to the points list on left-click."""
    if event == cv2.EVENT_LBUTTONDOWN:
        if len(points) < 4:
            points.append((x, y))
            print(f"[INFO] Point {len(points)} added: ({x}, {y})")
        else:
            print("[WARNING] Already 4 points selected. Press SPACE to save or R to reset.")

# --- Main Script ---
print("[INFO] Loading parking lot image...")
# Load the original image
original_image = cv2.imread(IMAGE_PATH)
if original_image is None:
    print(f"[ERROR] Could not load image from path: {IMAGE_PATH}")
    exit()

# Resize it once before the loop
resized_image = cv2.resize(original_image, (1300, 650), interpolation=cv2.INTER_AREA)

# Clear the coordinates file at the start
with open(COORDINATES_FILE, "w") as f:
    pass
print(f"[INFO] '{COORDINATES_FILE}' cleared for new session.")

print("\n" + "="*40)
print("INSTRUCTIONS:")
print(" - Click 4 corners to define a parking slot.")
print(" - Press 'SPACE' to save the current slot.")
print(" - Press 'R' to reset the 4 points for the current slot.")
print(" - Press 'ESC' to exit and close.")
print("="*40 + "\n")


cv2.namedWindow(WINDOW_NAME)
cv2.setMouseCallback(WINDOW_NAME, mouse_callback)

while True:
    # Work on a copy of the image to keep the original clean
    image_copy = resized_image.copy()

    # Draw circles at each clicked point for the current slot
    for point in points:
        cv2.circle(image_copy, center=point, radius=5, color=(0, 0, 255), thickness=-1) # Red dot

    # If we have points, draw lines between them to form the shape
    if len(points) > 1:
        pts_array = np.array(points, np.int32)
        # For polylines, the array must be of shape (num_points, 1, 2)
        pts_array = pts_array.reshape((-1, 1, 2))
        cv2.polylines(image_copy, [pts_array], isClosed=True, color=(0, 255, 0), thickness=2) # Green lines

    cv2.imshow(WINDOW_NAME, image_copy)

    # Wait for a key press
    key = cv2.waitKey(1) & 0xFF

    # --- Key Handlers ---
    # SPACE key: Save the points if we have exactly 4
    if key == 32: # ASCII for spacebar
        if len(points) == 4:
            parking_lot_count += 1
            print(f"[SUCCESS] Parking lot #{parking_lot_count} saved!")
            # Flatten the list of tuples for writing to the file
            flat_points = [coord for point in points for coord in point]
            with open(COORDINATES_FILE, 'a') as file:
                file.write("{} {} {} {} {} {} {} {}\n".format(*flat_points))
            points.clear() # Clear points for the next slot
        else:
            print(f"[WARNING] You must select exactly 4 points to save. You have {len(points)}.")

    # R key: Reset the current points
    elif key == ord('r'):
        print("[INFO] Points for the current slot have been reset.")
        points.clear()

    # ESC key: Exit the program
    elif key == 27: # ASCII for Esc
        print("[INFO] Exiting the program.")
        break

cv2.destroyAllWindows()
print(f"\n[COMPLETE] Saved a total of {parking_lot_count} parking slots to '{COORDINATES_FILE}'.")