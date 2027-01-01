# Integration notes: new architecture (1 January 2027)

The model now runs on a computer, not on the phone. This replaces the on-device TFLite/Android instruction
in `handover_person2_person4.md` and handover packages r1 to r4.

    ESP32-CAM --JPEG/MJPEG--> computer (inference service) --HTTP/WebSocket--> Flutter app
                                                        main ESP32: motors and safety, separate

| Person | Needs from Person 1 | Person 1 needs back |
|---|---|---|
| 2 (Flutter) | `inference_service_api.md`; no model file in the app | agreement on result fields, or changes |
| 3 (ESP32-CAM) | what the receiver accepts: MJPEG or still JPEG | stream address, resolution, frame rate |
| 4 (control/safety) | detections are information only, may be stale or wrong | how they want to receive results |

Until Persons 2 and 4 agree, the schema is a draft. No actuator command is sent by any Person 1 code.
Testing so far used saved images and a simulated camera only.
