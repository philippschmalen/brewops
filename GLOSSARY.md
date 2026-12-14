# BrewOps

Telemetry for the office coffee machines: what they brew, and how they are kept running.

## Language

**Machine card**:
A single machine's summary tile in the Machines panel of a dashboard.
_Avoid_: Machine tile, machine widget

**Staff dashboard**:
The full view used by office staff and facilities, including machine upkeep details and the forms for logging brews and maintenance.
_Avoid_: Admin view, main dashboard

**Reception screen**:
The visitor-facing view shown on the monitor in reception, with no internal upkeep details and no forms.
_Avoid_: Lobby dashboard, visitor dashboard

**Maintenance event**:
A logged upkeep occurrence on a machine, of type descale, refill, repair or error.
_Avoid_: Service record, ticket

**Error** (a Maintenance event type):
A Maintenance event recording a machine fault, optionally with a machine error code such as E14.
_Avoid_: Fault, alert
