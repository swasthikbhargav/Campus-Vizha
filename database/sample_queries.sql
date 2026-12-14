-- New illustrative queries prepared during cleanup; not original authored SQL.
SELECT id, name, category, venue FROM core_event WHERE status = 'Approved';
SELECT e.name, COUNT(r.id) AS registrations FROM core_event e LEFT JOIN core_registration r ON r.event_id = e.id GROUP BY e.id, e.name ORDER BY registrations DESC;
SELECT dept, COUNT(*) AS total FROM core_registration GROUP BY dept;
SELECT e.name, u.username, r.status FROM core_registration r JOIN core_event e ON e.id = r.event_id JOIN core_customuser u ON u.id = r.student_id;
SELECT event_name, AVG(rating) AS average_rating FROM core_feedback GROUP BY event_name;
