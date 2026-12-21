# The error report (fixture)

## Every code and its kind

Every code a component can produce, with its kind.

### The front server's

| Code | Kind | Note |
|---|---|---|
| `front.unexpected` | The service's | |
| `front.too_many_reports` | The service's | Never shown: the page drops the report |

### The Onshape integration's

| Code | Kind | Note |
|---|---|---|
| `onshape.still_reading` | Can act on | Nothing: the page sends the same pick again by itself and never shows it |

### Printer delivery's

Every `delivery.*` code is one the user can act on, except `delivery.request_too_large`, a
failure of the service.

| Code | Kind | Note |
|---|---|---|
| `delivery.already_paired` | Can act on | Never shown: no relay of now sends it |

### The wizard's own

| Code | Kind | Note |
|---|---|---|
| `wizard.part_over_size` | Can act on | "<file name> is <size>. PenguinSlicer takes parts up to 7.5 MB, so it was not added." |

## Actions

No action in the fixture.
