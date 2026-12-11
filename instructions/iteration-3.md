# Iteration 3 — Move the data into a database, at production scale

So far the data has lived in `data.json`. Replace it with a real database. Use whatever you'd reach for in production — relational or NoSQL (for example Postgres, MySQL, SQLite, MongoDB, DynamoDB), anything — the choice is yours; be ready to say why.

This service is meant to run in production, where it would hold around 50,000 agents, 500,000 shifts and several million assignments, and serve many requests at once. **Performance matters:** both endpoints should stay fast at that size, not just on the sample data. Feel free to revisit decisions you made in earlier iterations.

## What to do

- Design the data model (schema, collections, keys, indexes) for agents, shifts, qualifications and assignments.
- Consider using an ORM, ODM or query builder (for example EF Core, Prisma, SQLAlchemy, Hibernate, Mongoose) if it fits your stack. Native queries are fine too.
- Load the seed data from `data.json` into the database once, so the API starts from the same state it does today.
- Make **both** endpoints read and write the database instead of the file. `data.json` is now just the seed — nothing reads it at request time.

## Rules

- The two endpoints keep the exact same contracts and status codes from Iterations 1 and 2. Nothing changes for a client calling the API.
- A booking must be **atomic**: two requests trying to take the last spot on a shift must not both succeed. Decide how you enforce that (a transaction, a constraint, a lock, a conditional write) and be ready to explain it.
- The business rules for availability and booking are unchanged: qualified, not expired, not double-booked, and the shift's headcount.

## Done when

- The app boots from an empty database, loads the seed, and serves both endpoints.
- Booking Marc onto `shf_2` persists and survives a restart.
- Every status code from Iterations 1 and 2 still behaves identically.
- Two concurrent bookings for the last spot don't both win.
- You can explain what each endpoint costs as the data grows, and why.

## What we evaluate
- Data model design.
- How you keep bookings safe under concurrent requests.
- Whether the solution would hold up at production volume, and how you reasoned about it.
- Your reasoning for the choices you made, which we'll discuss in the interview.

*This is the last coding iteration. Commit it and we'll dig into the design together in the interview.*
