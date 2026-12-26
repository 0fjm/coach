# Live ride outlook

Draft · [Specification](specification.md) · [Implementation](implementation.md)

The later interaction is hands-free and short. For “Where will I be in two hours, and can I check into a hotel there?” a phone or companion client provides the active route and a fresh location fix. Trainer projects the rider onto the route, updates the ETA using recent progress, and returns a likely locality and one or two practical stops with the evidence behind their hours or late check-in.

## Deliver in stages

1. **Progress replay.** Simulate riders on recorded or synthetic traces, then trial manual progress input on an actual ride. Use a route kilometer and time as the fallback. Measure forecast error and how often the arrival window changes the shortlist.
2. **Phone location.** Prototype a companion client using phone GPS as the initial source. Compare device integration only if it can expose current fixes at the needed cadence. The existing stdio MCP is machine-local, so choose an authenticated, rider-controlled bridge or run a compatible service on the phone. Keep Garmin credentials on the Trainer side. Make location sharing session-scoped, with controls to start and stop it.
3. **Live matching and connectivity.** Match using recent fixes, direction, accuracy and previous along-route progress. Handle repeated sections, detours and stale fixes without jumping to another pass. Preserve the active route and baseline profile locally for use without reception. Show freshness for any stop data retained where the provider permits offline use.
4. **Spoken query and reply.** Trial a low-distraction voice flow with brief output covering ETA range, locality, best stop and one backup. Provide a one-action contact or navigation handoff. Test moving use only after stopped-use validation of GPS, connectivity loss, phone background behavior and audio interaction.
5. **Overnight verification.** Evaluate access to date-specific inventory after the basic live experience works. Verify late check-in separately. For after-midnight arrivals, confirm the intended booking night because a hotel may treat arrival as part of the preceding night's reservation.

The live milestone is a reliable two-hour forecast with a usable fallback when GPS, data service, or place hours are unavailable. Room inventory can improve the answer when supported by a provider or direct confirmation.
