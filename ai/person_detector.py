# from ultralytics import YOLO

# class PersonDetector:

#     def __init__(self, model_path="ai/best.pt"):
#         self.model = YOLO(model_path)

#     def detect(self, frame):

#         results = self.model(frame, conf=0.4)

#         persons = []

#         for r in results:
#             for box in r.boxes:

#                 cls = int(box.cls[0])

#                 # class 0 = person
#                 if cls == 0:
#                     x1, y1, x2, y2 = box.xyxy[0].tolist()

#                     persons.append({
#                         "bbox": [x1, y1, x2, y2],
#                         "confidence": float(box.conf[0])
#                     })

#         return persons