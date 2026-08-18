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
from ultralytics import YOLO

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
        self.detection_interval = 0.1  # Detection interval in seconds
        
        # State variable to enable/disable tracking dynamically
        self.is_following = False

        # Load YOLO model
        self.model = YOLO("yolov8n-face-lindevs.pt")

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
                    results = self.model(frame, verbose=False)

                    face_found = False

                    for r in results:
                        boxes = r.boxes
                        if len(boxes) > 0:
                            # Select the first detected face
                            box = boxes[0]
                            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()

                            # Calculate center coordinates of bounding box
                            center_x = (x1 + x2) / 2.0
                            center_y = (y1 + y2) / 2.0

                            # Normalize pixel coordinates to [-1.0, 1.0] range
                            norm_x = -(center_x - (img_w / 2.0)) / (img_w / 2.0)
                            norm_y = (center_y - (img_h / 2.0)) / (img_h / 2.0)

                            # Limit values to bounds
                            norm_x = max(-1.0, min(1.0, norm_x))
                            norm_y = max(-1.0, min(1.0, norm_y))

                            console.print(
                                f"[bold green]FollowFace: Face tracked at norm_x={norm_x:.2f}, norm_y={norm_y:.2f}[/bold green]"
                            )

                            # Move pupils
                            try:
                                self.emotionalmotor_proxy.pupposition(float(norm_x), float(norm_y))
                            except Exception as e:
                                console.print(f"[bold red]Pupil Position Error: {e}[/bold red]")

                            face_found = True
                            break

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

        # Reset pupils to center when tracking is disabled
        if not self.is_following:
            try:
                self.emotionalmotor_proxy.pupposition(0.0, 0.0)
            except Exception as e:
                console.print(f"[bold red]Reset Pupil Position Error: {e}[/bold red]")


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


