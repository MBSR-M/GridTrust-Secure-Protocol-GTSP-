# Experimental meter gateway adapter

`MeterGateway` turns a meter energy-read request into the existing `meter.read` prototype call and validates the returned channel, integer value and unit. It requires an already authenticated `verge.VergeClient` and an issued capability; callers own connection and credential lifecycle. It does not discover devices, store readings, implement retries, perform attestation, verify real meter accuracy or establish a production gateway security boundary. The example protocol server returns a simulated value.

From the repository root:

```powershell
$env:PYTHONPATH = "securelink"
py -3.13 -m gateway.demo
py -3.13 -m unittest discover -s gateway/tests -v
```

To use with the transport prototype, install `securelink/` as explained in its README and pass an authenticated `VergeClient` to `MeterGateway`. This code has not received independent security or interoperability review.
