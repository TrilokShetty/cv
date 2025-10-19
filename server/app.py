import cv2
import numpy as np
from ultralytics import YOLO
from flask import Flask, Response, jsonify
from flask_cors import CORS
import threading

app = Flask(__name__)
CORS(app)

# --------------------------
# Load YOLO model
# --------------------------
model = YOLO("best.pt")

# --------------------------
# Load slot coordinates
# --------------------------
parking_lot_coords = []
try:
    with open("slot_coordinates.txt") as f:
        lines = [line.strip() for line in f.readlines()]

    for i, line in enumerate(lines):
        coords = line.split()
        top_left = (int(coords[0]), int(coords[1]))
        top_right = (int(coords[2]), int(coords[3]))
        bottom_right = (int(coords[4]), int(coords[5]))
        bottom_left = (int(coords[6]), int(coords[7]))
        coord = np.array([top_left, top_right, bottom_right, bottom_left])
        parking_lot_coords.append(coord)
except FileNotFoundError:
    print("Error: 'slot_coordinates.txt' not found. Please ensure the file exists in the same directory.")
    exit()


total_slots_count = len(parking_lot_coords)

# Assign slot IDs: p1, p2, ...
slot_ids = [f"p{i+1}" for i in range(total_slots_count)]

# --------------------------
# Shared state for thread safety
# --------------------------
lock = threading.Lock()
available_slots_count = total_slots_count
slot_status = {slot_ids[i]: "available" for i in range(total_slots_count)}

# --------------------------
# Camera Setup
# --------------------------
# Use camera index 0 for webcam, or a file path for a video file.
camera = cv2.VideoCapture("parking_final_merged.mp4")


def generate_frames():
    global available_slots_count, slot_status

    while True:
        ret, frame = camera.read()
        if not ret:
            # If video ends, reset to the beginning to loop it
            print("Video ended, restarting...")
            camera.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue

        frame = cv2.resize(frame, (1300, 650))
        current_available_count = total_slots_count
        temp_status = {slot_id: "available" for slot_id in slot_ids}

        # Draw initial slots in green
        for coords in parking_lot_coords:
            cv2.polylines(frame, [np.array(coords, np.int32)], True, (0, 255, 0), 2)

        # YOLO predictions
        results = model.predict(frame, verbose=False)
        result = results[0]

        for box in result.boxes:
            class_id = box.cls[0].item()
            if class_id == 0.0:  # Assuming class_id 0 is 'vehicle'
                cord = box.xyxy[0].tolist()
                cord = [round(x) for x in cord]
                
                # Calculate the center of the bounding box
                cx = (cord[0] + cord[2]) // 2
                cy = (cord[1] + cord[3]) // 2

                # Check if the center of the detected vehicle is inside any parking slot
                for idx, arr in enumerate(parking_lot_coords):
                    if cv2.pointPolygonTest(np.array(arr, np.int32), (cx, cy), False) >= 0:
                        if temp_status[slot_ids[idx]] == "available":
                            current_available_count -= 1
                        temp_status[slot_ids[idx]] = "occupied"
                        # Draw the occupied slot in red
                        cv2.polylines(frame, [np.array(arr, np.int32)], True, (0, 0, 255), 2)

        # Add slot ID text labels to each parking spot
        for idx, coords in enumerate(parking_lot_coords):
            # Calculate the center of the polygon to place the text
            moments = cv2.moments(np.array(coords, np.int32))
            if moments["m00"] != 0:
                cx = int(moments["m10"] / moments["m00"])
                cy = int(moments["m01"] / moments["m00"])
            else:
                # Fallback if centroid calculation fails
                cx, cy = coords[0]

            slot_id = slot_ids[idx]
            font_scale = 0.6
            font_thickness = 2
            
            # Center the text inside the slot
            text_size, _ = cv2.getTextSize(slot_id, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness)
            text_x = cx - text_size[0] // 2
            text_y = cy + text_size[1] // 2
            
            # Draw a black outline for better contrast
            cv2.putText(frame, slot_id, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), font_thickness + 2, cv2.LINE_AA)
            # Draw the white text
            cv2.putText(frame, slot_id, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), font_thickness, cv2.LINE_AA)
        
        # Update global shared state using the lock for thread safety
        with lock:
            available_slots_count = current_available_count
            slot_status = temp_status.copy()

        # Display the available slot count on the frame
        cv2.putText(frame, f"Available Slots: {current_available_count}", (50, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3, cv2.LINE_AA)

        # Encode frame as JPEG for streaming
        ret, buffer = cv2.imencode('.jpg', frame)
        if not ret:
            continue
        
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


@app.route("/video_feed")
def video_feed():
    return Response(generate_frames(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/api/status")
def api_status():
    with lock:
        # Create a copy of the shared data to ensure thread safety
        status_data = {
            "total_slots": total_slots_count,
            "available_slots": available_slots_count,
            "occupied_slots": total_slots_count - available_slots_count,
            "slot_details": slot_status.copy()
        }
    return jsonify(status_data)


if __name__ == "__main__":
    # Use 0.0.0.0 to make it accessible on your local network
    app.run(host="0.0.0.0", port=5000, debug=False)