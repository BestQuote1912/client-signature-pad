# Client signature pad

A stylus signing tool for client documents. Open a PDF (or pick one from the on-device library), signature boxes are found automatically, the client signs with a pen or finger, and the signed PDF is saved straight into the client's folder in OneDrive after a one-time Microsoft sign-in.

Live at https://bestquote1912.github.io/client-signature-pad/

- `index.html`: the app
- `lib/`: pdf-lib 1.17.1, pdf.js 3.11.174 (legacy build), MSAL Browser 2.39.0

No client data is stored here. Documents stay on the device until saved to OneDrive.
