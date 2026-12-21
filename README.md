# Eventologists — Django Event Management System

## Week 1 Scope & Module Mapping

Core features are organized into modular Django apps (`accounts`, `dashboard`, `events`, `vendors`, `bookings`, `guests`) rather than creating empty placeholder apps:

| Task Requirement | Current Coverage in Eventologists | Notes |
| :--- | :--- | :--- |
| Accounts & Customers | `accounts`, `guests` | Auth, user ownership scoping, and guest/RSVP records |
| Event Services & Plans | `events`, `vendors` | Event setup, vendor assignment, and planning workflows |
| Bookings & Payments | `bookings` (`0001_initial`, `0002_payment`) | Booking management, payment tracking, and PDF receipts |
| Reporting & Exports | `dashboard`, `guests`, `bookings` | KPI summary, CSV export, and ReportLab PDF exports |
| Enquiries & Quotations | Planned / Scope Note | Handled within existing event/booking flow for Week 1; separate modules can be added in a later sprint if required |
