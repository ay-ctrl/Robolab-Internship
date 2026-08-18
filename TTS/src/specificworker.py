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

import tempfile, os, subprocess, sys
import threading, time
import wave

from piper import PiperVoice
from piper.config import SynthesisConfig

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
            self.start_speaker_keeper()
            self.timer.timeout.connect(self.compute)
            self._tts = configData.get("tts", "festival")
            self.timer.start(self.Period)

        self.voice = PiperVoice.load("./src/es_ES-sharvard-medium.onnx", "./src/es_ES-sharvard-medium.onnx.json")
        self.syn_config = SynthesisConfig(volume=0.4, speaker_id=1) # 0 male, 1 female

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
            self.is_speaking = True
            self.habla(text_to_say)

    def habla(self, text):
        try:
            print(text)
            self.pyttshtts(text)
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

        print("Play audio: ", text)
        
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = tmp.name

        try:
            with wave.open(wav_path, "wb") as wav_file:
                self.voice.synthesize_wav(text, wav_file, syn_config=self.syn_config)
            try:
                self.emotionalmotor_proxy.talking(True, text)
            except Exception:
                pass

            cmd = ["play", "-q", wav_path]
            
            if self.pitch is not None:
                cmd += ["pitch", str(int(self.pitch))]
            if self.tempo is not None:
                cmd += ["tempo", str(self.tempo)]

            subprocess.run(cmd, check=True)

        except FileNotFoundError:
            print("The 'play' (SoX) command was not found on the system.")
        except subprocess.CalledProcessError as e:
            print(f"Error playing with SoX: {e}")
        except Exception as e:
            print(f"Error occurred during audio synthesis: {e}")
        finally:
            try:
                self.emotionalmotor_proxy.talking(False,"")
            except Exception:
                pass
            try:
                if os.path.exists(wav_path):
                    os.remove(wav_path)
            except Exception:
                pass

    def Speech_setPitch(self, pitch):
        self.pitch = pitch * 4  
        print(f"New Pitch: {self.pitch}")

    def Speech_setTempo(self, tempo):
        self.tempo = tempo / 10
        print(f"New Tempo: {self.tempo}")

    # --- KEEPING SPEAKER ALIVE ---
    def start_speaker_keeper(self):
        keeper_thread = threading.Thread(target=self._continuous_speaker_alive, daemon=True)
        keeper_thread.start()

    def _continuous_speaker_alive(self):
        cmd = [
        "play", "-q", "-n", "-c1", 
        "synth", "sine", "22000", 
        "gain", "-40"
        ]

        while True:
            try:
                process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                process.wait()
                print("White noise is being played to keep the speaker active.")
            except Exception as e:
                time.sleep(2)
    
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
    # RoboCompEmotionalMotor.void self.emotionalmotor_proxy.talking(bool setTalk,)

    ######################
    # From the RoboCompRecorder you can call this methods:
    # RoboCompRecorder.bool self.recorder_proxy.recording(bool rec)

