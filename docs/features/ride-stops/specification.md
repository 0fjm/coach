# Fuel and overnight stops along a cycling route

Draft · Feature 2 · [Research](../research.md)

## Rider workflow

Select a planned route, departure time, and pace estimate or rider profile. Ask where to buy food or water along the way, which hotels can be reached near the end of the day, or where the route is likely to be two hours after departure. The same workflow can start from manually supplied progress during a ride. Automatic GPS and voice interaction are covered in the outlook.

## Requirements

- Use the selected route's ordered geometry as the reference. Accept departure as an offset-aware timestamp, plus optional start progress by route kilometer, named checkpoint, or unambiguous coordinate. For a look-ahead, return an along-route position and ETA range, with a locality when supported by geocoding. Identify the nearest named locality as such where the position is outside it.
- Estimate moving time by segment using rider pace, elevation and surface where available. Add planned stops to obtain elapsed arrival time. Use historical pace only when comparable data supports it and return an uncertainty range and data coverage.
- Search within a selected section or arrival window for fuel-station shops, convenience shops, food stops, and hotels. Return the route kilometer, place-local arrival window, detour distance and time where verifiable, applicable hours, source and lookup time, and contact or map links. Prefer options open throughout the ETA window and offer a reachable backup where available.
- Distinguish forecourt or pump access from shop access where the provider supplies separate schedules. For lodging, report three facts independently when available: reception hours, late check-in policy, and room inventory for the requested night and occupancy. Offer a phone number or property link when verification is needed. A property listing alone leaves all three unknown.
- Express hours as open throughout the arrival window, closed throughout, overlaps a closing or opening, or unknown. Mark recurring hours used outside the dated schedule as typical. Preserve partial coverage on provider errors and report when no verified option fits the window.
- Route timing works locally. Place searches are optional network requests with a clear provider and bounded search area. Send only the route samples and query types required by the provider. Keep precise location, route and training data out of analytics and provider credentials out of the repo.

## Acceptance examples

- A shop that is open at query time and closed at the predicted 22:30 arrival is identified as closed. A nearby shop closing during the ETA range is flagged, with an earlier or later reachable backup if one is found.
- A station with 24-hour pumps and no shop hours displays unknown shop access. A hotel with a 24-hour listing and no room or check-in data displays unknown inventory and check-in policy.
- A route crossing midnight or a time-zone boundary uses the stop's local arrival date and time. A loop passing a place twice treats each pass as a separate opportunity, respecting the rider's supplied progress.
- When the places provider times out or returns no suitable candidates, the rider still sees the route forecast and the actual lookup outcome.
