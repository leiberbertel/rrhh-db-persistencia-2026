USE rrhh;
SET NAMES utf8mb4 COLLATE utf8mb4_unicode_ci;

ALTER TABLE empleados
  ADD COLUMN empl_direccion     VARCHAR(100) NULL AFTER empl_dpto_ID,
  ADD COLUMN empl_ciudad_ID     INT NULL AFTER empl_direccion,
  ADD COLUMN empl_borrado       TINYINT(1) NOT NULL DEFAULT 0 AFTER empl_ciudad_ID,
  ADD COLUMN empl_fecha_retiro  DATE NULL AFTER empl_borrado,
  ADD CONSTRAINT fk_empl_ciudad FOREIGN KEY (empl_ciudad_ID) REFERENCES ciudades (ciud_ID);

UPDATE empleados e
  JOIN departamentos d  ON d.dpto_ID = e.empl_dpto_ID
  JOIN localizaciones l ON l.localiz_ID = d.dpto_localiz_ID
   SET e.empl_direccion = l.localiz_direccion,
       e.empl_ciudad_ID = l.localiz_ciudad_ID
 WHERE e.empl_ciudad_ID IS NULL;
