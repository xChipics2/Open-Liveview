# Unity Capture (DirectShow virtual webcam filter)

`UnityCaptureFilter32.dll` and `UnityCaptureFilter64.dll` come unmodified from
[schellingb/UnityCapture](https://github.com/schellingb/UnityCapture) (`Install/` folder).
The filter is distributed under the **MIT license** by its author, Bernhard Schelling.

Open Liveview registers them with the device name **"Open Liveview"** from *Settings → Virtual webcam*
(equivalent to `regsvr32 "UnityCaptureFilter64.dll" "/i:UnityCaptureName=Open Liveview"`), so video apps
list the webcam under that name. *Uninstall* runs `regsvr32 /u` on both files.
