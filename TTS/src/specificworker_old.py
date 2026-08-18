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

import subprocess
import sys
from google_speech import Speech
import tempfile, os, subprocess

# import pyttsx3
sys.path.append("../")
try:
	from Queue import Queue
except ImportError:
	from queue import Queue

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from genericworker import *

max_queue = 100
charsToAvoid = ["'", '"', '{', '}', '[', '<', '>', '(', ')', '&', '$', '|', '#', '¿', '¡']

from rich.console import Console
import interfaces as ifaces
import os
console = Console(highlight=False)

try:
    import setproctitle
    setproctitle.setproctitle(os.path.basename(os.getcwd()))
except:
    pass

class SpecificWorker(GenericWorker):
    def __init__(self, proxy_map, configData, startup_check=False):
        super(SpecificWorker, self).__init__(proxy_map, configData)
        self.Period = configData["Period"]["Compute"]
        self.audioenviado = False
        self.is_speaking = False
        self.pitch = 1
        self.tempo = 1
        self.text_queue = Queue(max_queue)
        if startup_check:
            self.startup_check()
        else:
            self.timer.timeout.connect(self.compute)
            self._tts = configData.get("tts", "festival")
            self.timer.start(self.Period)

    def __del__(self):
        print('SpecificWorker destructor')

    @QtCore.Slot()
    def compute(self):
        if self.text_queue.empty():
            pass
        else:
            text_to_say = self.text_queue.get()
            for rep in charsToAvoid:
                text_to_say = text_to_say.replace(rep, '')
            #				shellcommand = "echo " + text_to_say  + " | padsp festival --tts"
            self.is_speaking = True
            self.habla(text_to_say)

    def habla(self, text):
        try:
            print(text)
            # self.emotionalmotor_proxy.talking(True)           
            # self.recorder_proxy.recording(False)
            self.pyttshtts(text)
            # self.recorder_proxy.recording(True)
            # self.emotionalmotor_proxy.talking(False)
            self.is_speaking = False
        except ImportError:
            print("Problema say with googgle")
            print("\033[91m To use google TTS you need to install gTTS package and playsound\033[00m")
            print("\033[91m You can try to install it with pip install gTTS playsound\033[00m")

    def Speech_isBusy(self):
        return self.is_speaking

    def Speech_say(self, text, owerwrite):
        if owerwrite:
            self.text_queue = Queue(max_queue)
        self.text_queue.put(text)
        return True

    def pyttshtts(self, text):
        """Síntesis TTS y reproducción directa"""
        speech = Speech(text, "es")
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            mp3_path = tmp.name
        try:
            # 1) Síntesis a MP3
            speech.save(mp3_path)

            # 2) Activar talking y reproducir el MP3 completo con los efectos deseados
            try:
                self.emotionalmotor_proxy.talking(True)
            except Exception:
                pass

            cmd = ["play", "-q", mp3_path]
            # pitch en cents (SoX), tempo factor (SoX)
            if self.pitch is not None:
                cmd += ["pitch", str(self.pitch)]
            if self.tempo is not None:
                cmd += ["tempo", str(self.tempo)]
            subprocess.run(cmd, check=True)

        except FileNotFoundError:
            print("No se encontró 'play' (SoX). Instala sox/libsox-fmt-mp3.")
        except subprocess.CalledProcessError as e:
            print(f"SoX falló: {e}")
        finally:
            try:
                self.emotionalmotor_proxy.talking(False)
            except Exception:
                pass
            try:
                os.remove(mp3_path)
            except Exception:
                pass



    def Speech_setPitch(self, pitch):

        self.pitch = pitch*4
        print(self.pitch)

    def Speech_setTempo(self, tempo):

        self.tempo = tempo/10
        print(self.tempo)
    
    def startup_check(self):
        QTimer.singleShot(200, QApplication.instance().quit)
    # ===================================================================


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
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.talking(bool setTalk)

    ######################
    # From the RoboCompRecorder you can call this methods:
    # RoboCompRecorder.bool self.recorder_proxy.recording(bool rec)

