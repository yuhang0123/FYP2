import torch
from ultralytics import YOLO
import cv2

# Set device to M2 GPU
device = "mps" if torch.backends.mps.is_available() else "cpu"
print(f"Using device: {device}")

# Load a pre-trained model
model = YOLO("yolo11n.pt") 

# Run on Mac's webcam (0) to test
# In real project, this 'source' will be the Tello drone stream
results = model.predict(source=0, device=device, show=True)