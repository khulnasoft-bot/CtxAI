import http from 'k6/http';
import { check, sleep } from 'k6';

// Test configuration
export let options = {
    stages: [
        { duration: '1m', target: 10 },   // Ramp up to 10 users over 1 minute
        { duration: '3m', target: 50 },   // Stay at 50 users for 3 minutes
        { duration: '1m', target: 100 },  // Ramp up to 100 users over 1 minute
        { duration: '2m', target: 100 },  // Stay at 100 users for 2 minutes
        { duration: '1m', target: 0 },    // Ramp down to 0 users
    ],
    thresholds: {
        http_req_duration: ['p(95)<500'], // 95% of requests should be below 500ms
        http_req_failed: ['rate<0.1'],    // Error rate should be below 10%
    },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:50001';

export default function () {
    // Health check
    let healthResponse = http.get(`${BASE_URL}/health`);
    check(healthResponse, {
        'health status is 200': (r) => r.status === 200,
        'health response time < 200ms': (r) => r.timings.duration < 200,
    });

    // Simulate a simple message request (if API key available)
    const apiKey = __ENV.API_KEY;
    if (apiKey) {
        const payload = JSON.stringify({
            context_id: `test-${__VU}-${__ITER}`,
            message: 'Hello, this is a load test message',
            lifetime_hours: 1
        });

        const params = {
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${apiKey}`,
            },
        };

        let messageResponse = http.post(`${BASE_URL}/api/message`, payload, params);
        check(messageResponse, {
            'message status is 200 or 400': (r) => r.status === 200 || r.status === 400,
            'message response time < 10000ms': (r) => r.timings.duration < 10000,
        });
    }

    // Random sleep between 1-5 seconds to simulate user think time
    sleep(Math.random() * 4 + 1);
}