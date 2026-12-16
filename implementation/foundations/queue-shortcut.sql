SELECT t.tool_id, MAX(h.hold_id) AS hold_id FROM tools t JOIN holds h ON t.tool_id = h.tool_id WHERE t.state = 'shelf' AND h.cancelled IS NULL GROUP BY t.tool_id ORDER BY t.tool_id
