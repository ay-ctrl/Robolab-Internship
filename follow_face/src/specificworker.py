#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
#    Copyright (C) 2026 by YOUR NAME HERE
#
#    This file is part of RoboComp
#
#    RoboComp is free software: you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation, either version 3 of the License, or
#    (at your option) any later version.
#
#    RoboComp is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with RoboComp.  If not, see <http://www.gnu.org/licenses/>.
#

import os
import time
import cv2
import numpy as np

from PySide6 import QtCore
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from rich.console import Console

from genericworker import *
import interfaces as ifaces

console = Console(highlight=False)

try:
    import setproctitle
    setproctitle.setproctitle(os.path.basename(os.getcwd()))
except Exception:
    pass


class SpecificWorker(GenericWorker):
    def __init__(self, proxy_map, configData, startup_check=False):
        super(SpecificWorker, self).__init__(proxy_map, configData)
        self.Period = configData["Period"]["Compute"]

        self.last_detection_time = 0
        self.detection_interval = 0.1  
        
        self.is_following = False

        self.net = cv2.dnn.readNetFromONNX("yolov8n-face-lindevs.onnx")

        if startup_check:
            self.startup_check()
        else:
            self.timer.timeout.connect(self.compute)
            self.timer.start(self.Period)

    def __del__(self):
        """Destructor"""
        pass

    def _timage_to_numpy(self, t_image):
        if t_image is None or not hasattr(t_image, 'image'):
            return None

        try:
            width = t_image.width
            height = t_image.height
            depth = getattr(t_image, 'depth', 3)

            img_array = np.frombuffer(t_image.image, dtype=np.uint8)
            frame = img_array.reshape((height, width, depth))

            return frame

        except Exception as e:
            console.print(f"[bold red]Image Conversion Error: {e}[/bold red]")
            return None
            
    def _detect_face(self, frame, conf_threshold=0.5):

        img_h, img_w = frame.shape[:2]

        # YOLOv8 input size
        input_size = 640

        # Resize
        resized = cv2.resize(frame, (input_size, input_size))

        # OpenCV blob
        blob = cv2.dnn.blobFromImage(
            resized,
            scalefactor=1 / 255.0,
            size=(input_size, input_size),
            swapRB=True,
            crop=False
        )

        self.net.setInput(blob)

        # Run inference
        output = self.net.forward()

        # YOLOv8 output:
        # (1, 5, 8400) for a single-class face model
        predictions = output[0].transpose(1, 0)

        best_detection = None
        best_confidence = 0.0

        scale_x = img_w / input_size
        scale_y = img_h / input_size

        for prediction in predictions:

            # YOLO format:
            # cx, cy, w, h, confidence
            cx, cy, w, h = prediction[:4]

            confidence = float(prediction[4])

            if confidence < conf_threshold:
                continue

            # Convert center format to corner format
            x1 = (cx - w / 2) * scale_x
            y1 = (cy - h / 2) * scale_y
            x2 = (cx + w / 2) * scale_x
            y2 = (cy + h / 2) * scale_y

            # Clamp coordinates
            x1 = max(0, min(img_w - 1, x1))
            y1 = max(0, min(img_h - 1, y1))
            x2 = max(0, min(img_w - 1, x2))
            y2 = max(0, min(img_h - 1, y2))

            if confidence > best_confidence:
                best_confidence = confidence
                best_detection = (
                    x1,
                    y1,
                    x2,
                    y2,
                    confidence
                )

        return best_detection

    @QtCore.Slot()
    def compute(self):
        # Process tracking only if active
        if not self.is_following:
            return True

        current_time = time.time()

        if current_time - self.last_detection_time >= self.detection_interval:
            self.last_detection_time = current_time

            try:
                t_image = self.camerasimple_proxy.getImage()
                frame = self._timage_to_numpy(t_image)

                if frame is not None:
                    img_h, img_w, _ = frame.shape

                    face_found = False

                    detection = self._detect_face(frame)

                    if detection is not None:

                        x1, y1, x2, y2, confidence = detection

                        # Calculate center coordinates
                        center_x = (x1 + x2) / 2.0
                        center_y = (y1 + y2) / 2.0

                        # Normalize pixel coordinates to [-1.0, 1.0]
                        norm_x = (center_x - (img_w / 2.0)) / (img_w / 2.0)
                        norm_y = (center_y - (img_h / 2.0)) / (img_h / 2.0)

                        # Limit values
                        norm_x = max(-1.0, min(1.0, norm_x))
                        norm_y = max(-1.0, min(1.0, norm_y))

                        console.print(
                            f"[bold green]"
                            f"FollowFace: Face tracked "
                            f"confidence={confidence:.2f}, "
                            f"norm_x={norm_x:.2f}, "
                            f"norm_y={norm_y:.2f}"
                            f"[/bold green]"
                        )

                        # Move pupils
                        try:
                            self.emotionalmotor_proxy.pupposition(
                                float(norm_x),
                                float(norm_y)
                            )
                        except Exception as e:
                            console.print(
                                f"[bold red]Pupil Position Error: {e}[/bold red]"
                            )

                        face_found = True

                    # Reset eyes to center if no face is detected
                    if not face_found:
                        try:
                            self.emotionalmotor_proxy.pupposition(0.0, 0.0)
                        except Exception:
                            pass

            except Exception as e:
                console.print(f"[bold red]Compute Execution Error: {e}[/bold red]")

        cv2.waitKey(1)
        return True

    def startup_check(self):
        print(f"Testing RoboCompCameraSimple.TImage from ifaces.RoboCompCameraSimple")
        test = ifaces.RoboCompCameraSimple.TImage()
        QTimer.singleShot(200, QApplication.instance().quit)

    def FollowFace_following(self, setFollow):
        """
        Enables or disables face tracking state based on setFollow parameter.
        """
        self.is_following = bool(setFollow)
        console.print(f"[bold blue]FollowFace state updated: is_following = {self.is_following}[/bold blue]")



    # ===================================================================
    # ===================================================================


    ######################
    # From the RoboCompCameraSimple you can call this methods:
    # RoboCompCameraSimple.TImage self.camerasimple_proxy.getImage()

    ######################
    # From the RoboCompCameraSimple you can use this types:
    # ifaces.RoboCompCameraSimple.TImage

    ######################
    # From the RoboCompEmotionalMotor you can call this methods:
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.expressAnger()
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.expressDisgust()
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.expressFear()
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.expressJoy()
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.expressSadness()
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.expressSurprise()
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.isanybodythere(bool isAny)
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.listening(bool setListening)
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.pupposition(float x, float y)
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.talking(bool setTalk, str texto)


