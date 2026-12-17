# Connect DSMR Reader

DSMR Reader can get its telegrams from this container over TCP, instead of reading
the cable itself. Then this container is the only reader of the cable.

Written for DSMR Reader 5.11.0.

## What you need

- DSMR Reader and this container on the same Docker network, so that the name
  `p1-reader` resolves. In the compose file that network is `smarthome`.
- Room for a pause: from the moment you stop DSMR Reader until it runs again, it
  stores no readings. That takes a minute or two.

## Switch over

1. In the web interface of DSMR Reader, under Configuration, set the input method to
   "Network socket (IPv4)", the address to `p1-reader` and the port to `3020`. Save.

2. Take the cable out of the compose file of DSMR Reader, service `dsmr`. Otherwise a
   reset of the setting puts two readers on one port again:

   ```yaml
   # devices:
   #   - /dev/serial/by-id/usb-FTDI_FT232R_USB_UART_XXXXXXXX-if00-port0:/dev/ttyUSB0
   ```

   Use the path your own compose file has.

3. Stop DSMR Reader.
4. Start this container and wait for `First valid telegram received` in its log.
5. Start DSMR Reader again. It reads the setting only when it starts.

## What to expect

DSMR Reader opens a new connection for every reading, about ten times a minute. The
container does not log each one; it counts them in the summary line it writes every
five minutes. [Check that it works](check-that-it-works.md) shows that line.

DSMR Reader stores about nine readings a minute, whether it reads the cable itself or
this container.

## Roll back

Restore the compose file of DSMR Reader, set the input method back to "Serial port",
stop this container and start DSMR Reader.
