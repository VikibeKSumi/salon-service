# Salon-Service

Salon-Service is a full-stack salon service provider with front-end, back-end with agentic solution to help you with customer services. It can create automated bookings, display it, list available services and slots. Users can interact from the telegram messaging platform with the agent and seamlessly get the servicing actions performed. 


**Homepage:** [homepage](https://salon-service.hornbillbytes.workers.dev)  
**owner's page:** [owner's page](https://salon-service.hornbillbytes.workers.dev/owners/login) use test email: `owner@salon.com` password: `<test-password>`  
**Backend api:** [api link](https://salon-service-48tm.onrender.com/)  
**Join telegram bot:** [bot link](https://t.me/salon_service_bot) or serach `@salon_service_bot` in telegram app

## Features
- **Webhook:** Telegram calls the app on each message; requests are verified with a secret header and deduplicated in Redis
- **Systems interaction:** Multiple APIs interaction. Postgres, redis, telegram, llm, fastapi
- **Front-end:**
- **Back-end:** Authentication
- **Agentic AI:**
- **Observability:**
- **local and production environment:**
- **Monorepo:**

## Tool stack
- Python
- Astro
- LangChain
- LangGraph
- LangSmith
- Fast API/REST API
- GCP
- Deployment : Render, Cloudflare, Neon(Postgres), Upstash(Redis)
- Docker
- OpenAI

## System architecture

![System architecture diagram](assets/system.svg)

**Legend**
| Shape | Meaning |
| --- | --- |
| Plain rectangle | Independent system |
| Curve rectangle | Components |
| Single line | Call flow | 
| Parallel line | Dependent on external independent system |

## Known limitations
- replies lost after 3 failed sends
- background tasks lost on restart
- 4xx errors retried
- 429 retry_after ignored
- same-user race
- chat memory lost on restart (InMemorySaver)
- the email step not sending anything

## Roadmap
- Locust load testing
- Unit testing
- Booking reminder


