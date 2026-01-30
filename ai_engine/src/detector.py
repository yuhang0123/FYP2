import torch
from ultralytics import YOLO
import cv2

class AIDetector:
    def __init__(self, model_path="yolo11n.pt"):
        # 1. Setup Device (M2 GPU)
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        print(f"AI Engine initialized on: {self.device}")
        
        # 2. Load Model
        try:
            self.model = YOLO(model_path)
        except Exception as e:
            print(f"Error loading YOLO model from {model_path}: {e}")
            raise
        
    def process_frame(self, frame):
        """
        Takes a raw frame, runs AI, and returns the boxed image + detection data.
        Returns: (annotated_frame, person_count)
        """
        if frame is None:
            return None, 0  # Consistent return type

        try:
            # 3. Run Inference
            # verbose=False keeps the terminal clean 
            results = self.model.predict(source=frame, device=self.device, verbose=False)
            
            # 4. Get the 'Painted' image (with boxes)
            annotated_frame = results[0].plot()
            
            # 5. Extract specific data (temporarily counting 'person' class)
            # Class 0 is 'person' in YOLO
            person_count = 0
            if len(results[0].boxes) > 0:
                detections = results[0].boxes.cls.tolist()
                person_count = detections.count(0)
            
            return annotated_frame, person_count
        except Exception as e:
            print(f"Error processing frame: {e}")
            return None, 0
