# Casa design

- **Idea:** a shelf at home. Every device is drawn as itself (TV, tablet, phone) and its own screen says how it is. A disconnected device has its screen off. This is the one signature element; everything else stays quiet.
- **Color:** wall `#d3dcd6`, paper `#e9eeea`, ink `#17211f`, wood `#7d5a3c`, action `#a8380f`, lit screen `#ffd9a0`. Dark mode follows the system. Tokens are at the top of `web/app.css`.
- **Type:** Bricolage Grotesque for titles and device names, Instrument Sans for the rest. Both are bundled, nothing loads from the network.
- **Motion:** press feedback 160 ms, message 200 ms, a slow glow on a device being checked. Nothing else moves. Off with "reduce motion".
- **Rules:** one filled button per block; touch targets at least 48 px; Italian copy that says what happens and what stays ("dati e accessi restano"); every change is confirmed first, and undo is offered where it exists.
- **Not done:** the usual three drafts were skipped because the user asked for the MVP without stops. Their feedback on the first build replaces that choice.
