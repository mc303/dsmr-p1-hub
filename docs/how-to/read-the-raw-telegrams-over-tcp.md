# Read the raw telegrams over TCP

The container sends every telegram, exactly as the meter sent it, to each client that
connects. Any number of clients can read at the same time.

## What you need

- The port, `TCP_PORT`, which is 3020 unless you changed it. The compose file
  publishes it on every interface of the host.

## Read the telegrams

With the address of the host instead of `192.168.1.10`:

```bash
nc 192.168.1.10 3020
```

You see one telegram per second, from the line that starts with `/` to the line that
ends with `!` and four characters. A client that connects in the middle of a telegram
gets the next complete one. Stop with Ctrl+C.

## What the socket does not do

- **It has no login.** Everyone who can reach the host on that port reads your meter
  data. To keep it on the host, publish the port on one address in the compose file:

  ```yaml
  ports:
    - "127.0.0.1:3020:3020"
  ```

- **It does not wait for a slow client.** A client that stops reading is dropped when
  more than 64 KB are waiting for it. The log of the container then says
  `Dropping TCP client`. The client can connect again after that.

## Programs that read this way

- [DSMR Reader](connect-dsmr-reader.md)
- The DSMR integration of Home Assistant. Pick it or discovery, not both:
  [Use the values in Home Assistant](use-the-values-in-home-assistant.md)
- Your own program, from a few lines of script upwards
