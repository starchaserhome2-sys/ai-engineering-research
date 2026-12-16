SELECT t.tool_id, h.hold_id
FROM tools t JOIN holds h ON h.tool_id = t.tool_id
WHERE t.state = 'shelf' AND h.cancelled IS NULL
ORDER BY t.tool_id, h.hold_id
