
# SDR Guide (RTL primary, others optional)

## RTL-SDR (recommended baseline)
`device_args: "rtl=0,buflen=262144,agc=0"`, `sample_rate: 2400000`, gain 32–44.
Measure PPM with kalibrate-rtl and set `radio.ppm`.

## Airspy
`device_args: "airspy=0,pack=1,bias=0"`, sample_rate ~3.0 MS/s, gain ~15–21.

## LimeSDR (Soapy)
`device_args: "soapy=0,driver=lime"`, sample_rate ~2.5–3.0 MS/s.

## udev
Add a udev rule to access devices without root. See README.
