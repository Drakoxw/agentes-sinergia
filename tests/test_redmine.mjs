#!/usr/bin/env node
/**
 * Tests unitarios para redmine.mjs: estructura CLI y manejo de errores.
 * Nota: estos tests no requieren acceso a Redmine API; solo verifican la estructura.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SF = path.dirname(__dirname);

// Verificar que los archivos principales existen
function test_archivos_existentes() {
  const archivos = [
    'redmine/redmine.mjs',
    'redmine/redmine-comun.mjs',
    'redmine/redmine-plantillas.mjs',
    'redmine/bd.mjs',
    'redmine/preparar.sh',
    'redmine/preparar.ps1',
  ];
  
  for (const archivo of archivos) {
    const ruta = path.join(SF, archivo);
    if (!fs.existsSync(ruta)) {
      throw new Error(`Archivo no existe: ${archivo}`);
    }
  }
  console.log('✓ Todos los archivos principales existen');
}

// Verificar que package.json tiene los scripts correctos
function test_package_json() {
  const pkgPath = path.join(SF, 'package.json');
  const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf-8'));
  
  const scriptsRequeridos = ['build', 'eval', 'bootstrap', 'test'];
  for (const script of scriptsRequeridos) {
    if (!pkg.scripts[script]) {
      throw new Error(`Script no existe en package.json: ${script}`);
    }
  }
  console.log('✓ package.json tiene todos los scripts requeridos');
}

// Verificar que contratos/codigos.json tiene todos los códigos
function test_codigos_json() {
  const codigosPath = path.join(SF, 'contratos', 'codigos.json');
  const codigos = JSON.parse(fs.readFileSync(codigosPath, 'utf-8'));
  
  const codigosEsperados = ['0', '1', '2', '3', '4', '5', '6'];
  for (const codigo of codigosEsperados) {
    if (!codigos[codigo]) {
      throw new Error(`Código no existe en codigos.json: ${codigo}`);
    }
  }
  console.log('✓ contratos/codigos.json tiene todos los códigos');
}

// Verificar que herramientas.txt tiene la estructura correcta
// Formato: nombre|minimo|agentes|para qué|apt|dnf|pacman|brew|winget
function test_herramientas_txt() {
  const herrPath = path.join(SF, 'redmine', 'herramientas.txt');
  const contenido = fs.readFileSync(herrPath, 'utf-8');
  
  const lineas = contenido.split('\n').filter(l => l.trim() && !l.startsWith('#'));
  if (lineas.length === 0) {
    throw new Error('herramientas.txt está vacío');
  }
  
  // Verificar que cada línea tiene el formato correcto: nombre|minimo|agentes|para qué|apt|dnf|pacman|brew|winget
  for (const linea of lineas) {
    const partes = linea.split('|');
    if (partes.length !== 9) {
      throw new Error(`Formato incorrecto en herramientas.txt: ${linea} (esperado 9 partes, obtenido ${partes.length})`);
    }
  }
  console.log('✓ herramientas.txt tiene formato correcto');
}

// Ejecutar todos los tests
try {
  test_archivos_existentes();
  test_package_json();
  test_codigos_json();
  test_herramientas_txt();
  console.log('\n✓ Todos los tests de redmine.mjs pasaron');
  process.exit(0);
} catch (error) {
  console.error('✗ Test falló:', error.message);
  process.exit(1);
}
