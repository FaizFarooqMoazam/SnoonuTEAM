# Snoonu Driver UI Prototype

A mobile-style web application simulating a delivery driver interface for Snoonu. Built with React, TypeScript, and Vite.

## What It Shows

- **Driver Dashboard**: Active orders, earnings stats, and quick actions
- **Live Map View**: Google Maps integration showing routes from driver location to delivery destination
- **Order Management**: View orders with pickup/dropoff labels, customer info, and addresses
- **QR Code Scanning**: Simulated delivery verification system
- **Order Completion**: Animated confirmation when orders are completed

## How It Works

- Press **"A"** to accept new orders
- Press **"N"** to complete current order (shows green checkmark animation)
- Click order card to open camera/QR scanner modal
- Navigate using bottom tabs: Home, Orders, Profile
- QR codes available at: http://localhost:3000/qr-codes

## Running the App

```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

App runs on `http://localhost:3000`

## Tech Stack

React 18 • TypeScript • Vite • React Router • Google Maps API • html5-qrcode
