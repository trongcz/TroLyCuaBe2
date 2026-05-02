import cv2

class CameraService:
    def __init__(self):
        self.cap = None

    def start(self, index):
        self.cap = cv2.VideoCapture(index)

    def stop(self):
        if self.cap:
            self.cap.release()
            self.cap = None

    def read(self):
        if not self.cap:
            return None

        ret, frame = self.cap.read()
        return frame if ret else None