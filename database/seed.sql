USE portal_iccp;

INSERT INTO categorias (nombre, descripcion)
VALUES
('Institucional', 'Comunicados oficiales del instituto'),
('Académico', 'Noticias relacionadas con actividades educativas'),
('Especialidades', 'Actividades de formación técnico-profesional'),
('Comunidad', 'Actividades de la comunidad educativa')
ON DUPLICATE KEY UPDATE
    descripcion = VALUES(descripcion);