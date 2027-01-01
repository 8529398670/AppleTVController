# To do

## Replace pyatv with our own Python

**Goal:** our own code for the parts of Apple's protocols this app uses, so that it does not rely on pyatv or on
what pyatv brings with it.

**Why:** pyatv 0.18.0 asks for `srptools>=0.2.0`, with no upper limit, and srptools 2.0.0 breaks it: HomePods do
not connect, and PIN pairing would fail. So srptools has to stay at 1.0.1, and nothing but a comment in
`app/requirements.txt` says so. `.venv-probes` still has 2.0.0, so do not pair from the probes. Another
package's update can do the same again.

### What the app uses

Only `app/devices/apple.py` imports pyatv, behind the `Driver` and `Connection` classes of
`app/devices/driver.py`. A driver of our own can take its place without changing the rest.

| Needed | Protocol |
|---|---|
| Pairing with a PIN, and HomePods without one | HomeKit pairing (SRP), for AirPlay and Companion |
| Encrypted connections from the saved keys | AirPlay and Companion |
| What plays, the queue, artwork, position, shuffle | MRP, inside AirPlay |
| Volume, and choosing speakers | MRP, inside AirPlay |
| Buttons, including double press and hold | MRP or Companion |
| Apps: listing them, opening one or a link | Companion |
| Keyboard, swipes, power on and off | Companion |
| Asking one address what it is | mDNS, sent to that address |

Which protocol pyatv uses for each is to be checked while building it. Not needed: streaming sound to a
device (RAOP), and old Apple TVs (DMAP).

### What it can be built from

- SRP and HKDF: written in this repo with Python's own `hashlib`, `hmac` and `pow`. It does everything srptools
  does for us, so srptools is removed and never needed again.
- X25519, Ed25519 and ChaCha20-Poly1305: PyNaCl, which the app already has. Do not write these ourselves.
- MRP's messages are protobuf. Either keep `protobuf`, or read and write the few that are used.
- `zeroconf` is used by `app/devices/discovery.py` itself, so it stays for now.

### Steps

Each one is tried on a real Apple TV and a HomePod, with pyatv still there to compare with and go back to.

- [ ] Record what pyatv sends and receives for each row above, as test data without any keys in it
- [ ] SRP of our own, in this repo. Its tests use fixed values (published ones, and some recorded once from
      srptools 1.0.1), so they do not need srptools either
- [ ] Encrypted connection with the saved pairings, so that nothing has to be paired again
- [ ] Companion: apps, links, keyboard, swipes, power
- [ ] AirPlay and MRP: what plays, buttons, volume, speakers, artwork, queue
- [ ] HomePods, which connect without a PIN
- [ ] Pairing with a PIN
- [ ] Run on the new driver for a while, then take pyatv, srptools and what else they brought out of
      `app/requirements.txt`

pyatv itself imports srptools, so the package can only go when pyatv does, or when pyatv is given our SRP in its
place. Until then it stays at 1.0.1.
