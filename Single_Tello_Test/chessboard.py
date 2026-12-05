import cv2
import numpy as np


class ChessboardDetector:
    def find_corners(self, frame):
        grey_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return cv2.goodFeaturesToTrack(grey_frame, 300, 0.1, 2)

    def find_centre(self, corners):
        if corners is None or len(corners) == 0:
            return None

        mid_x = np.median(corners[:, :, 0])
        mid_y = np.median(corners[:, :, 1])
        return int(np.round(mid_x)), int(np.round(mid_y))

    def draw_centre(self, centre, frame):
        cv2.circle(frame, centre, 5, (255, 0, 0), -1)
        return frame

    def detect(self, frame):
        corners = self.find_corners(frame)
        centre = self.find_centre(corners)
        if centre is None:
            return None

        self.draw_centre(centre, frame)
        return centre


_detector = ChessboardDetector()


def detect_chessboard(frame):
    return _detector.detect(frame)


def main():
    video = cv2.VideoCapture("Single_Tello_Test/Tello_video.mp4")
    detector = ChessboardDetector()

    try:
        print(video.get(cv2.CAP_PROP_FPS))
        while True:
            ok, frame = video.read()
            if not ok:
                break

            centre = detector.detect(frame)
            if centre is not None:
                print(*centre)
            cv2.imshow("First Frame", frame)
            if cv2.waitKey(20) & 0xFF == ord("q"):
                break
    finally:
        video.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
