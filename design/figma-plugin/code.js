const C = {
  background: '#0B1120', shell: '#111827', panel: '#172033',
  accent: '#2563EB', text: '#F8FAFC', muted: '#94A3B8',
  border: '#263244', success: '#22C55E', warning: '#F59E0B',
  error: '#EF4444', active: '#1C3053', link: '#93C5FD', white: '#FFFFFF',
};

const MARKER = 'm2-design-role';
const WIDTH = 1440;
const HEIGHT = 900;
const SIDEBAR = 248;
const HEADER = 64;

const paths = {
  logo: 'M4 19V5h16M8 15v-3m4 3V9m4 6V6',
  collapse: 'M4 5h16v14H4zM9 5v14m7-10-2 3 2 3',
  home: 'm3 11 9-7 9 7M5 10v10h14V10M10 20v-6h4v6',
  upload: 'M12 16V4m-4 4 4-4 4 4M4 15v5h16v-5',
  data: 'M4 6c0-4 16-4 16 0s-16 4-16 0v12c0 4 16 4 16 0V6M4 12c0 4 16 4 16 0',
  quality: 'M12 3 4 6v6c0 4 4 7 8 9 4-2 8-5 8-9V6zM8 12l3 3 5-6',
  chart: 'M4 4v16h16M8 16v-4m4 4V8m4 8V5',
  spark: 'M12 2l2.6 7.4L22 12l-7.4 2.6L12 22l-2.6-7.4L2 12l7.4-2.6z',
  branch: 'M6 4v16m0-4c8 0 12-3 12-10m-3 3 3-3 3 3M3 17l3 3 3-3',
  risk: 'M12 3 2 20h20zM12 9v4m0 3v1',
  trend: 'm3 17 6-6 4 4 8-8m-6 0h6v6',
  chat: 'M4 4h16v12H9l-5 4zM8 9h8m-8 3h5',
  report: 'M6 3h8l4 4v14H6zM14 3v5h4M9 12h6m-6 4h6',
  settings: 'M12 8a4 4 0 1 0 0 8 4 4 0 1 0 0-8zM12 3v2m0 14v2M3 12h2m14 0h2M6 6l1.5 1.5m9 9L18 18M18 6l-1.5 1.5m-9 9L6 18',
  plug: 'M9 3v5m6-5v5M7 8h10v3a5 5 0 0 1-10 0zM12 16v5',
  plus: 'M12 5v14M5 12h14',
  folder: 'M3 6h7l2 2h9v11H3z',
  chevron: 'm10 6 6 6-6 6',
  book: 'M12 6c-3-2-6-2-9-2v14c4 0 7 1 9 3 2-2 5-3 9-3V4c-3 0-6 0-9 2v15',
};

function paint(hex) {
  return [{ type: 'SOLID', color: {
    r: parseInt(hex.slice(1, 3), 16) / 255,
    g: parseInt(hex.slice(3, 5), 16) / 255,
    b: parseInt(hex.slice(5, 7), 16) / 255,
  } }];
}

function box(parent, name, width, height, fill, radius = 0, border) {
  const node = figma.createFrame();
  node.name = name;
  parent.appendChild(node);
  node.resize(width, height);
  node.fills = fill ? paint(fill) : [];
  node.cornerRadius = radius;
  node.clipsContent = false;
  if (border) node.strokes = paint(border);
  return node;
}

function place(node, x, y) {
  node.x = x;
  node.y = y;
  return node;
}

function flow(node, mode, gap, horizontal = 0, vertical = 0) {
  node.layoutMode = mode;
  node.primaryAxisSizingMode = 'FIXED';
  node.counterAxisSizingMode = 'FIXED';
  node.itemSpacing = gap;
  node.paddingLeft = node.paddingRight = horizontal;
  node.paddingTop = node.paddingBottom = vertical;
  return node;
}

let fonts;

async function loadFonts() {
  for (const family of ['Inter', 'Roboto', 'Arial']) {
    const styles = family === 'Arial' ? ['Regular', 'Bold', 'Bold'] : ['Regular', 'Medium', 'Semi Bold'];
    const candidates = styles.map(style => ({ family, style }));
    try {
      await Promise.all(candidates.map(font => figma.loadFontAsync(font)));
      return { regular: candidates[0], medium: candidates[1], strong: candidates[2] };
    } catch (error) {
      console.warn('Could not load ' + family + ': ' + error);
    }
  }
  throw new Error('No supported font family could be loaded.');
}

function text(parent, name, value, size, line, color = C.text, weight = 'regular') {
  const node = figma.createText();
  parent.appendChild(node);
  node.name = name;
  node.fontName = fonts[weight];
  node.fontSize = size;
  node.lineHeight = { unit: 'PIXELS', value: line };
  node.textAutoResize = 'WIDTH_AND_HEIGHT';
  node.characters = value;
  node.fills = paint(color);
  return node;
}

function icon(parent, name, symbol, color = C.muted, size = 18) {
  const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
    + '<path d="' + paths[symbol] + '" fill="none" stroke="' + color
    + '" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const node = figma.createNodeFromSvg(svg);
  parent.appendChild(node);
  node.name = name;
  node.rescale(size / 24);
  return node;
}

function dot(parent, name, color) {
  const node = figma.createEllipse();
  parent.appendChild(node);
  node.name = name;
  node.resize(6, 6);
  node.fills = paint(color);
  return node;
}

function component(library, name, width, height, fill, x, y, radius = 0, border) {
  const node = figma.createComponent();
  library.appendChild(node);
  node.name = name;
  node.resize(width, height);
  node.fills = fill ? paint(fill) : [];
  node.clipsContent = false;
  node.cornerRadius = radius;
  if (border) node.strokes = paint(border);
  return place(node, x, y);
}

function instance(parent, master, name, x, y) {
  const node = master.createInstance();
  node.name = name;
  parent.appendChild(node);
  return place(node, x, y);
}

function iconTile(parent, name, symbol, size) {
  const tile = box(parent, name, size, size, C.active, 8);
  place(icon(tile, name + ' icon', symbol, C.link), (size - 18) / 2, (size - 18) / 2);
  return tile;
}

const NAVIGATION_GROUPS = [
  ['WORKSPACE', [['Home', 'home'], ['Data Import', 'upload'], ['Data Explorer', 'data'],
    ['Data Quality', 'quality'], ['Analytics Studio', 'chart']]],
  ['INTELLIGENCE', [['AI Insights', 'spark'], ['Root Cause', 'branch'], ['Risk Assessment', 'risk'],
    ['Opportunities', 'trend'], ['AI Consultant', 'chat']]],
  ['MANAGEMENT', [['Reports', 'report'], ['Settings', 'settings']]],
];

function makeSidebar(library) {
  const sidebar = component(library, 'Shell / Sidebar', SIDEBAR, HEIGHT, C.shell, 24, 56);
  place(iconTile(sidebar, 'Product mark', 'logo', 32), 20, 20);
  place(text(sidebar, 'Product name', 'AI Business Analyst', 14, 20, C.text, 'strong'), 62, 26);
  place(icon(sidebar, 'Collapse sidebar', 'collapse', C.muted, 16), 212, 28);


  const navigation = place(flow(box(sidebar, 'Navigation', 216, 566), 'VERTICAL', 20), 16, 88);
  for (const [label, items] of NAVIGATION_GROUPS) {
    const group = flow(box(navigation, label, 216, 20 + items.length * 38), 'VERTICAL', 2);
    const heading = box(group, label + ' label', 216, 20);
    const caption = place(text(heading, 'Group title', label, 10, 16, C.muted, 'strong'), 12, 0);
    caption.letterSpacing = { unit: 'PIXELS', value: 1 };
    for (const [title, symbol] of items) {
      const active = title === 'Home';
      const row = flow(box(group, title, 216, 36, active ? C.active : null, 6), 'HORIZONTAL', 10, 12);
      row.counterAxisAlignItems = 'CENTER';
      icon(row, title + ' icon', symbol, active ? C.link : C.muted, 16);
      text(row, 'Label', title, 13, 18, active ? C.text : C.muted, active ? 'strong' : 'medium');
    }
  }

  const connection = place(box(sidebar, 'AI Connection', 216, 68, C.panel, 8, C.border), 16, 808);
  place(text(connection, 'Panel title', 'AI Connection', 13, 18, C.text, 'strong'), 12, 12);
  place(dot(connection, 'Disconnected indicator', C.warning), 13, 42);
  place(text(connection, 'Connection state', 'Disconnected', 12, 16, C.muted), 26, 37);
  place(icon(connection, 'Configure AI connection', 'settings'), 185, 25);
  return sidebar;
}

function makeHeader(library) {
  const header = component(library, 'Shell / Header', WIDTH - SIDEBAR, HEADER, C.shell, 296, 56);
  fillHeader(header);
  return header;
}

function fillHeader(header) {
  const crumb = place(flow(box(header, 'Breadcrumb', 320, 32), 'HORIZONTAL', 10), 32, 16);
  crumb.counterAxisAlignItems = 'CENTER';
  text(crumb, 'Workspace', 'Workspace', 13, 18, C.muted, 'medium');
  icon(crumb, 'Breadcrumb separator', 'chevron', C.muted, 14);
  text(crumb, 'Current page', 'Home', 13, 18, C.text, 'strong');
  const control = place(box(header, 'Settings control', 36, 36, C.panel, 8, C.border), header.width - 68, 14);
  place(icon(control, 'Settings icon', 'settings'), 9, 9);
  place(box(header, 'Header divider', header.width, 1, C.border), 0, HEADER - 1);
}

function makeButton(library, title, symbol, width, primary, x) {
  const node = component(library, 'Button / ' + title, width, 42,
    primary ? C.accent : C.panel, x, 160, 8, primary ? undefined : C.border);
  flow(node, 'HORIZONTAL', 8, 14);
  node.counterAxisAlignItems = 'CENTER';
  icon(node, title + ' icon', symbol, primary ? C.white : C.link, 16);
  text(node, 'Label', title, 13, 18, primary ? C.white : C.text, 'strong');
  return node;
}

function makeOverview(root) {
  const overview = place(box(root, 'Workspace overview', 1128, 154), 280, 281);
  text(overview, 'Section heading', 'Workspace overview', 18, 24, C.text, 'strong');
  const cards = place(flow(box(overview, 'Overview cards', 1128, 114), 'HORIZONTAL', 16), 0, 40);
  const stats = [
    ['Datasets', '0', 'data'],
    ['Analysis Projects', '0', 'folder'],
    ['Generated Reports', '0', 'report'],
    ['AI Connection Status', 'Disconnected', 'plug'],
  ];
  for (const [label, value, symbol] of stats) {
    const card = box(cards, label, 270, 114, C.panel, 10, C.border);
    place(iconTile(card, label, symbol, 32), 16, 15);
    place(text(card, 'Metric label', label, 13, 18, C.muted, 'medium'), 60, 22);
    place(text(card, 'Illustrative value', value, value === '0' ? 26 : 18, 32, C.text, 'strong'), 16, 59);
  }
}

function makeDetails(root) {
  const projects = place(box(root, 'Recent Projects', 724, 256, C.panel, 10, C.border), 280, 459);
  place(text(projects, 'Section heading', 'Recent Projects', 18, 24, C.text, 'strong'), 20, 18);
  place(box(projects, 'Section divider', 722, 1, C.border), 1, 56);
  const empty = place(flow(box(projects, 'Empty state', 682, 146), 'VERTICAL', 8), 21, 83);
  empty.counterAxisAlignItems = 'CENTER';
  iconTile(empty, 'Projects', 'folder', 40);
  text(empty, 'Empty state title', 'No analysis projects yet', 15, 22, C.text, 'strong');
  text(empty, 'Empty state description', 'Start a new analysis or explore a sample dataset to get started.', 13, 18, C.muted);

  const system = place(box(root, 'System status', 388, 256, C.panel, 10, C.border), 1020, 459);
  place(text(system, 'Section heading', 'System status', 18, 24, C.text, 'strong'), 20, 18);
  place(box(system, 'Section divider', 386, 1, C.border), 1, 56);
  const rows = [
    ['Local Analytics', 'Ready', C.success],
    ['AI Provider', 'Disconnected', C.warning],
    ['Local Storage', 'Available', C.success],
  ];
  rows.forEach(([name, value, color], index) => {
    const row = place(box(system, name, 348, 48), 20, 67 + index * 48);
    place(text(row, 'Status label', name, 13, 18, C.text, 'medium'), 0, 15);
    const status = text(row, 'Illustrative state', value, 12, 18, C.muted);
    place(status, row.width - status.width, 15);
    place(dot(row, 'Status indicator', color), status.x - 14, 21);
    if (index < rows.length - 1) place(box(row, 'Status divider', 348, 1, C.border), 0, 47);
  });
}

function makeHome(root, sidebar, header, primary, secondary) {
  instance(root, sidebar, 'Sidebar', 0, 0);
  instance(root, header, 'Header', SIDEBAR, 0);
  const intro = place(box(root, 'Welcome', 1128, 170), 280, 99);
  place(text(intro, 'Welcome heading', 'Welcome to your workspace', 36, 46, C.text, 'strong'), 0, 0);
  place(text(intro, 'Workspace description',
    'Explore business data, uncover insights, and turn findings into decisions.', 15, 22, C.muted), 0, 54);
  instance(intro, primary, 'New Analysis', 0, 101);
  instance(intro, secondary, 'Explore Sample Dataset', 170, 101);
  makeOverview(root);
  makeDetails(root);

  makeFooter(root, 280, 1128);
}

function makeFooter(root, x, width) {
  const footer = place(box(root, 'Initiative footer', width, 65), x, 811);
  box(footer, 'Footer divider', width, 1, C.border);
  place(text(footer, 'Initiative', "An initiative of Nilsankar's Lab", 12, 18, C.muted, 'medium'), 0, 16);
  place(text(footer, 'Tagline', 'Explore. Experiment. Discover.', 12, 18, C.muted), 0, 36);
  const site = text(footer, 'Website', 'https://nilsankar.vercel.app/', 12, 18, C.link);
  place(site, footer.width - site.width, 16);
}

const SAMPLE = 'Service Operations';
const PERIOD = 'Apr–May 2026';
const PREVIEW_ROWS = [
  ['WO-0101', '2026-05-01', 'North', 'Preventive', '18.0', 'Met'],
  ['WO-0102', '2026-05-01', 'South', 'Corrective', '27.0', 'Late'],
  ['WO-0103', '2026-05-02', 'North', 'Corrective', '31.0', 'Late'],
  ['WO-0104', '2026-05-02', 'South', 'Preventive', '12.0', 'Met'],
  ['WO-0105', '2026-05-03', 'North', 'Preventive', '22.0', 'Met'],
];
const FIELDS = ['Work order', 'Closed date', 'Depot', 'Service type', 'Hours', 'SLA'];
const SLA = { Apr: [46, 44], May: [34, 44] };
const SCREENS = [
  ['import', 'Data Import', 'Workspace', dataImport],
  ['explorer', 'Data Explorer', 'Workspace', dataExplorer],
  ['quality', 'Data Quality', 'Workspace', dataQuality],
  ['analytics', 'Analytics Studio', 'Workspace', analytics],
  ['insights', 'AI Insights', 'Intelligence', insights],
  ['root-cause', 'Root Cause', 'Intelligence', rootCause],
  ['risk', 'Risk Assessment', 'Intelligence', risk],
  ['opportunities', 'Opportunities', 'Intelligence', opportunities],
  ['consultant', 'AI Consultant', 'Intelligence', consultant],
  ['reports', 'Reports', 'Management', reports],
  ['settings', 'Settings', 'Management', settings],
  ['ai-connection', 'AI Connection', 'Management', connection],
  ['collapsed', 'Analytics Studio · Collapsed Sidebar', 'Workspace', analytics],
];

function label(parent, value, x, y, size = 13, color = C.text, weight = 'regular') {
  return place(text(parent, value, value, size, size + 6, color, weight), x, y);
}

function copy(parent, name, value, x, y, width, color = C.muted, size = 13) {
  const node = label(parent, value, x, y, size, color);
  node.name = name;
  node.textAutoResize = 'HEIGHT';
  node.resize(width, node.height);
  return node;
}

function surface(parent, name, x, y, width, height, fill = C.panel) {
  return place(box(parent, name, width, height, fill, 10, C.border), x, y);
}

function panel(parent, title, x, y, width, height, note) {
  const node = surface(parent, title, x, y, width, height);
  label(node, title, 20, 16, 18, C.text, 'strong');
  if (note) copy(node, 'Panel description', note, 20, 46, width - 40);
  return node;
}

function rule(parent, x, y, width) {
  place(box(parent, 'Divider', width, 1, C.border), x, y);
}

function action(parent, value, x, y, width, primary = false) {
  const button = place(flow(box(parent, 'Action / ' + value, width, 36,
    primary ? C.accent : C.shell, 8, primary ? undefined : C.border), 'HORIZONTAL', 0, 10), x, y);
  button.primaryAxisAlignItems = 'CENTER';
  button.counterAxisAlignItems = 'CENTER';
  text(button, 'Label', value, 13, 18, primary ? C.white : C.text, 'strong');
  return button;
}

function field(parent, name, value, x, y, width, dropdown = false) {
  const control = place(box(parent, 'Field / ' + name, width, 62), x, y);
  label(control, name, 0, 0, 12, C.muted, 'medium');
  const input = surface(control, 'Value', 0, 22, width, 36, C.shell);
  label(input, value, 12, 8, 13);
  if (dropdown) place(icon(input, 'Open choices', 'chevron', C.muted, 14), width - 24, 11).rotation = -90;
  return control;
}

function table(parent, name, x, y, width, headings, rows, fractions, height = 34) {
  const columns = fractions.map(fraction => width * fraction);
  const grid = place(flow(box(parent, name, width, height * (rows.length + 1)), 'VERTICAL', 0), x, y);
  [headings, ...rows].forEach((values, index) => {
    const row = box(grid, index ? 'Row ' + index : 'Column headings', width, height, index ? null : C.shell);
    let left = 0;
    values.forEach((value, column) => {
      const cell = place(box(row, headings[column], columns[column], height), left, 0);
      label(cell, value, 10, 8, 12, index ? C.text : C.muted, index ? 'regular' : 'strong');
      left += columns[column];
    });
    rule(row, 0, height - 1, width);
  });
  return grid;
}

function metrics(parent, entries, y = 0) {
  const width = (parent.width - 16 * (entries.length - 1)) / entries.length;
  entries.forEach(([name, value, note], index) => {
    const card = surface(parent, name, index * (width + 16), y, width, 96);
    label(card, name, 16, 12, 12, C.muted, 'medium');
    label(card, value, 16, 29, 23, C.text, 'strong');
    label(card, note, 16, 62, 12, C.muted);
  });
}

function status(parent, value, x, y, color = C.warning) {
  const indicator = place(flow(box(parent, 'Status / ' + value, 24, 24), 'HORIZONTAL', 8), x, y);
  indicator.primaryAxisSizingMode = 'AUTO';
  indicator.counterAxisAlignItems = 'CENTER';
  dot(indicator, 'Status indicator', color);
  text(indicator, 'Status label', value, 12, 18, color, 'strong');
}

function detail(parent, title, body, y, color = C.muted) {
  label(parent, title, 20, y, 13, C.text, 'strong');
  copy(parent, title + ' details', body, 20, y + 23, parent.width - 40, color);
}

function dataImport(body, masters) {
  const source = panel(body, 'Add a dataset', 0, 0, 408, 600, 'Upload a local CSV or XLSX file.');
  const drop = surface(source, 'Drag-and-drop upload target', 20, 84, 368, 208, C.shell);
  drop.dashPattern = [6, 4];
  place(iconTile(drop, 'Upload file', 'upload', 40), 164, 24);
  const prompt = label(drop, 'Drag and drop a file here', 0, 78, 15, C.text, 'strong');
  prompt.x = (drop.width - prompt.width) / 2;
  action(drop, 'Browse Files', 116, 122, 136, true);
  label(source, 'Or try a sample dataset', 20, 314, 13, C.muted);
  instance(source, masters[3], 'Explore Sample Dataset', 20, 342);
  detail(source, 'Business context', 'Work orders closed by North and South service depots. Each row includes a service type, elapsed hours and recorded SLA outcome.', 422);

  const preview = panel(body, 'Imported file and preview', 424, 0, 704, 600, 'service-operations.xlsx  ·  XLSX  ·  204 rows × 6 columns');
  field(preview, 'Excel worksheet', 'Closed work orders', 20, 82, 224, true);
  field(preview, 'Dataset name', SAMPLE, 260, 82, 264);
  label(preview, 'Preview · first 5 rows in selected worksheet', 20, 168, 13, C.muted);
  table(preview, 'Imported rows', 20, 198, 664, FIELDS, PREVIEW_ROWS, [.17, .18, .14, .22, .12, .17], 40);
  action(preview, 'Continue to Data Explorer', 460, 534, 224, true);
}

function dataExplorer(body) {
  const data = panel(body, 'Dataset', 0, 0, 1128, 128);
  field(data, 'Active dataset', SAMPLE, 20, 52, 250, true);
  label(data, '204 rows  ·  6 columns  ·  ' + PERIOD, 296, 84, 14, C.muted);
  action(data, 'Continue to Data Quality', 884, 68, 224, true);
  const rows = panel(body, 'Records', 0, 144, 728, 460);
  field(rows, 'Search records', 'Search work orders…', 20, 56, 286);
  field(rows, 'Filter by depot', 'All depots', 322, 56, 190, true);
  const typed = ['Order · Text', 'Closed · Date', 'Depot · Text', 'Type · Text', 'Hours · Num', 'SLA · Text'];
  table(rows, 'Paginated data table', 20, 138, 688, typed, PREVIEW_ROWS, [.18, .19, .14, .19, .17, .13], 38);
  label(rows, 'Rows 1–5 of 204  ·  5 per page', 20, 403, 12, C.muted);
  action(rows, 'Previous', 440, 392, 88);
  label(rows, 'Page 1 of 41', 540, 401, 12, C.muted);
  action(rows, 'Next', 630, 392, 78);
  const columns = panel(body, 'Column profile', 744, 144, 384, 460);
  field(columns, 'Selected column', 'Hours', 20, 56, 344, true);
  detail(columns, 'Inferred type · Number', '201 values parse as numbers. Three need review.', 140);
  table(columns, 'Column statistics', 20, 205, 344, ['Statistic', 'Value'], [
    ['Numeric cells', '201'], ['Invalid cells', '3'], ['Max numeric value', '96 h'],
  ], [.65, .35], 36);
  field(columns, 'Correct column type', 'Number (decimal)', 20, 358, 190, true);
  action(columns, 'Save type', 226, 380, 138, true);
}

function dataQuality(body) {
  metrics(body, [
    ['Missing values', '8', 'Service type'], ['Duplicate records', '4', 'Exact repeat rows'],
    ['Invalid values', '3', 'Hours'], ['Type inconsistencies', '3', 'Same Hours cells'],
    ['Potential outliers', '2', 'Hours · retain for review'],
  ]);
  const issues = panel(body, 'Column issues', 0, 112, 608, 484, 'Raw import · 204 rows. Issue categories may overlap.');
  table(issues, 'Column-level quality indicators', 20, 84, 568, ['Column', 'Indicator', 'Count'], [
    ['Service type', 'Missing', '8'], ['Work order', 'Exact duplicate rows', '4'],
    ['Hours', 'Invalid numeric value', '3'], ['Hours', 'Inferred type mismatch', '3'],
    ['Hours', 'Potential outlier', '2'], ['SLA', 'Complete', '0'],
  ], [.34, .49, .17], 42);
  detail(issues, 'Selected issue · Exact duplicate rows', 'Compare repeated rows by work order ID and all field values before removing copies.', 402);
  const transform = panel(body, 'Review proposed transformation', 624, 112, 504, 484, 'Suggested action · remove 4 exact repeat rows in a derived copy.');
  status(transform, 'Awaiting approval', 20, 76);
  table(transform, 'Transformation preview', 20, 120, 464, ['Transformation preview', 'Before', 'After'], [
    ['Work-order rows', '204', '200'], ['Exact repeat rows', '4', '0'],
  ], [.58, .21, .21], 40);
  detail(transform, 'Other suggested actions', 'Label missing service types as Unknown. Review invalid hours and retain flagged outliers until validated.', 264);
  detail(transform, 'Original data preserved', 'Changes apply to a derived dataset only after confirmation.', 350);
  action(transform, 'Preview changes', 20, 426, 156);
  action(transform, 'Confirm and create copy', 192, 426, 208, true);
}

function chart(parent, title, x, y, width, marks, options = {}) {
  const node = panel(parent, title, x, y, width, 150);
  const left = 26;
  const span = width - 52;
  const baseline = 114;
  rule(node, left, baseline, span);
  marks.forEach(([caption, value], index) => {
    const step = span / marks.length;
    const center = left + step * (index + .5);
    const markHeight = Math.max(2, Math.round(value / (options.max || 100) * 54));
    place(box(node, caption + ' bar', Math.min(step / 2, 56), markHeight,
      index === 0 ? C.link : C.accent, 3), center - Math.min(step / 4, 28), baseline - markHeight);
    const printed = label(node, String(value) + (options.unit || ''), 0, baseline - markHeight - 18, 11, C.text, 'strong');
    printed.x = center - printed.width / 2;
    const key = label(node, caption, 0, 123, 11, C.muted);
    key.x = center - key.width / 2;
  });
}

function scatter(parent, x, y, width) {
  const node = panel(parent, 'Correlation check · illustrative records', x, y, width, 150);
  label(node, 'Elapsed hours vs. recorded SLA · 5 shown', 20, 47, 11, C.muted);
  rule(node, 94, 112, width - 120);
  rule(node, 94, 83, width - 120);
  label(node, 'Late', 20, 74, 11, C.muted);
  label(node, 'Met', 20, 103, 11, C.muted);
  label(node, '0 h', 90, 123, 11, C.muted);
  label(node, '40 h', width - 51, 123, 11, C.muted);
  for (const row of PREVIEW_ROWS) {
    place(dot(node, row[0] + ' · ' + row[4] + ' h · ' + row[5], C.link),
      91 + Number(row[4]) / 40 * (width - 120), row[5] === 'Met' ? 109 : 80);
  }
}

function analytics(body) {
  const controls = panel(body, 'Analysis configuration', 0, 0, body.width, 116);
  field(controls, 'Dataset', SAMPLE, 20, 48, 216, true);
  field(controls, 'Metric', 'Recorded SLA attained', 252, 48, 222, true);
  field(controls, 'Group by', 'Depot', 490, 48, 142, true);
  field(controls, 'Date filter', PERIOD, 648, 48, 148, true);
  field(controls, 'Chart selection', 'Overview', 812, 48, 176, true);
  metrics(body, [['Closed work orders', '200', '100 in each month'],
    ['May SLA attainment', '78%', '78 of 100 orders'], ['Apr → May change', '−12 pp', '90% → 78%']], 132);
  const half = (body.width - 16) / 2;
  chart(body, 'E1 · Monthly SLA attainment', 0, 244, half,
    Object.entries(SLA).map(([month, counts]) => [month, counts[0] + counts[1]]), { unit: '%' });
  chart(body, 'E2 · SLA attainment by depot', half + 16, 244, half,
    [['North · Apr', SLA.Apr[0] * 2], ['North · May', SLA.May[0] * 2],
      ['South · Apr', SLA.Apr[1] * 2], ['South · May', SLA.May[1] * 2]], { unit: '%' });
  chart(body, 'E3 · May distribution of valid hours', 0, 410, half,
    [['0–<12 h', 20], ['12–<24 h', 50], ['24–<48 h', 24], ['48+ h', 6]], { max: 50 });
  scatter(body, half + 16, 410, half);
  copy(body, 'Analytical finding', 'Finding · North fell from 92% to 68% while South held at 88% [E1, E2].', 0, 577, body.width, C.text);
}

function insights(body) {
  const summary = panel(body, 'Executive summary', 0, 0, 1128, 124);
  copy(summary, 'Illustrative interpretation',
    'SLA attainment fell from 90% in April to 78% in May. North accounted for all 12 additional late orders. Review North’s queue before making staffing changes.', 20, 52, 776);
  action(summary, 'Refresh insights', 920, 44, 184, true);
  metrics(body, [['Performance', '−12 pp', 'SLA change [E1]'], ['Concentration', '12 orders', 'Additional late orders at North [E2]'],
    ['Data coverage', '200 orders', 'Reviewed work-order view [E0]']], 140);
  const findings = panel(body, 'Key findings', 0, 252, 1128, 300, 'Each interpretation links back to a sample analytical result.');
  table(findings, 'Findings and implications', 20, 83, 1088, ['Category', 'Finding', 'Evidence', 'Business implication'], [
    ['Performance', 'May closed with 22 late orders', 'E1 · Monthly SLA', 'Review service reliability'],
    ['Concentration', 'North fell from 92% to 68%', 'E2 · Depot SLA', 'Start investigation at North'],
    ['Data coverage', 'Staffing hours are unavailable', 'E0 · Dataset schema', 'Defer staffing conclusions'],
  ], [.17, .28, .24, .31], 52);
}

function rootCause(body) {
  const problem = panel(body, 'Selected business problem', 0, 0, 1128, 112);
  field(problem, 'Problem', 'SLA attainment declined in May', 20, 48, 320, true);
  label(problem, '90% → 78% overall · North 92% → 68% · South unchanged at 88%', 370, 78, 14, C.text);
  const factors = panel(body, 'Potential contributing factors', 0, 128, 650, 439,
    'These are hypotheses. Comparative results show where the change occurred.');
  detail(factors, 'North queue delays · investigate', 'North logged 16 late orders in May vs. 4 in April [E2]. Queue timestamps are needed to establish when delays arose.', 92);
  rule(factors, 20, 181, 610);
  detail(factors, 'Changes in service mix · alternative explanation', 'Different types of jobs may need more time. Compare within service type after reviewing missing classifications [E0].', 196);
  rule(factors, 20, 285, 610);
  detail(factors, 'Changes in SLA definitions · alternative explanation', 'Check whether the same thresholds and timestamp rules were used in both months.', 300);
  const next = panel(body, 'Recommended investigation', 666, 128, 462, 439);
  detail(next, '1. Verify reporting rules', 'Confirm SLA definitions and check for data-entry changes.', 72);
  detail(next, '2. Match operational records', 'Collect assignment, dispatch and completion timestamps by work order.', 155);
  detail(next, '3. Compare like-for-like work', 'Compare by depot and service type. Request staffing records if comparing capacity.', 257);
}

function assessment(body, title, note, cards) {
  const overview = panel(body, title, 0, 0, 1128, 106, note);
  label(overview, SAMPLE + '  ·  ' + PERIOD, 20, 77, 12, C.link);
  cards.forEach(([name, category, level, color, evidence, benefit, actionText, considerations], index) => {
    const card = panel(body, name, index * 384, 122, 360, 446);
    label(card, category, 20, 47, 12, C.muted, 'medium');
    status(card, level, 20, 70, color);
    detail(card, 'Supporting evidence', evidence, 108);
    detail(card, benefit[0], benefit[1], 187);
    detail(card, actionText[0], actionText[1], 266);
    detail(card, 'Implementation considerations', considerations, 345);
  });
}

function risk(body) {
  assessment(body, 'Risk overview', 'Severity reflects potential impact and evidence available.', [
    ['Service reliability', 'Operations', 'High severity', C.warning,
      'North: 16 late orders in May vs. 4 in April [E2].',
      ['Potential impact', 'More customer follow-ups and missed service commitments.'],
      ['Mitigation', 'Review open North work orders and triage overdue jobs.'], 'Confirm escalation rules and review weekly.'],
    ['Incomplete classifications', 'Data quality', 'Moderate severity', C.link,
      'Eight raw rows lack service type [E0].',
      ['Potential impact', 'Service-type comparisons may omit some jobs.'],
      ['Mitigation', 'Use an Unknown group until classifications are confirmed.'], 'Preserve the source values and document changes.'],
    ['Hours reporting errors', 'Measurement', 'Moderate severity', C.link,
      'Three raw Hours cells fail numeric parsing [E0].',
      ['Potential impact', 'Cycle-time metrics may exclude affected orders.'],
      ['Mitigation', 'Check source entries and disclose exclusions.'], 'Validate flagged outliers separately.'],
  ]);
}

function opportunities(body) {
  assessment(body, 'Identified opportunities', 'Priorities indicate suggested sequencing for investigation and pilot work.', [
    ['Pilot queue triage', 'Process improvement', 'High priority', C.warning,
      'North accounted for all 12 additional late orders [E2].',
      ['Potential benefit', 'Identify late orders earlier and focus supervisor attention.'],
      ['Recommended action', 'Pilot a daily queue review at North.'], 'Track weekly SLA and use a pre-pilot baseline.'],
    ['Compare depot practices', 'Knowledge sharing', 'Medium priority', C.link,
      'South held steady at 88% across both months [E2].',
      ['Potential benefit', 'Identify practices worth testing at North.'],
      ['Recommended action', 'Compare routing and escalation practices.'], 'Account for differences in job mix and staffing.'],
    ['Improve data capture', 'Measurement', 'Medium priority', C.link,
      'Eight raw rows lack service type [E0].',
      ['Potential benefit', 'Improve comparison by service type.'],
      ['Recommended action', 'Review upstream fields with the dispatch team.'], 'Allow exceptions and review completeness weekly.'],
  ]);
}

function consultant(body) {
  const session = panel(body, 'Conversations', 0, 0, 268, 600);
  action(session, 'New conversation', 20, 55, 228, true);
  const current = surface(session, 'Active conversation', 20, 110, 228, 58, C.active);
  label(current, 'May service performance', 12, 8, 13, C.text, 'strong');
  label(current, SAMPLE, 12, 31, 12, C.muted);
  label(session, 'Suggested questions', 20, 200, 14, C.text, 'strong');
  ['Which depot changed most?', 'What evidence is missing?', 'How many orders were late?'].forEach((question, index) => {
    const suggestion = surface(session, question, 20, 232 + index * 52, 228, 40, C.shell);
    label(suggestion, question, 10, 10, 12, C.link);
  });

  const chat = panel(body, 'May service performance', 284, 0, 844, 600,
    'Active dataset · ' + SAMPLE + '  /  ' + PERIOD);
  status(chat, 'Ollama · Connected (example)', 602, 18, C.success);
  const question = surface(chat, 'User message', 344, 82, 480, 60, C.active);
  label(question, 'You', 14, 8, 11, C.link, 'strong');
  label(question, 'Where did SLA fall, and did staffing cause it?', 14, 29, 13);
  const answer = surface(chat, 'Assistant response', 20, 158, 804, 346, C.shell);
  label(answer, 'AI Consultant · Illustrative response', 20, 14, 13, C.link, 'strong');
  detail(answer, 'Calculation · Deterministic analytics', 'Overall SLA fell from 90% to 78%. North accounts for all 12 additional late orders [E1, E2].', 48);
  table(answer, 'Attached depot comparison', 20, 109, 764, ['Depot', 'Apr SLA', 'May SLA', 'Change'], [
    ['North', '46/50 · 92%', '34/50 · 68%', '−24 pp'], ['South', '44/50 · 88%', '44/50 · 88%', '0 pp'],
  ], [.24, .25, .25, .26], 32);
  detail(answer, 'AI interpretation · Insufficient data for a causal claim',
    'Staffing and dispatch timestamps are absent [E0]. The data show where SLA fell. To test a staffing explanation, compare shift coverage and queue times.', 220);
  label(answer, 'Evidence · E0 dataset schema  /  E1 monthly SLA  /  E2 depot comparison', 20, 304, 12, C.link);
  const composer = surface(chat, 'Message input', 20, 528, 702, 46, C.background);
  label(composer, 'Ask about your business data…', 14, 13, 13, C.muted);
  action(chat, 'Send', 738, 533, 86, true);
}

function reports(body) {
  const controls = panel(body, 'Generate executive report', 0, 0, 360, 600);
  field(controls, 'Dataset', SAMPLE, 20, 58, 320, true);
  field(controls, 'Analysis', 'May service performance', 20, 126, 320, true);
  label(controls, 'Report sections', 20, 216, 14, C.text, 'strong');
  ['Executive summary', 'Performance metrics', 'Evidence and limitations', 'Recommended actions'].forEach((title, index) => {
    const position = 250 + index * 40;
    const check = surface(controls, 'Selected / ' + title, 20, position, 18, 18, C.accent);
    label(check, '✓', 4, 0, 12, C.white, 'strong');
    label(controls, title, 48, position, 13);
  });
  action(controls, 'Generate report', 20, 423, 320, true);
  copy(controls, 'Format note', 'Possible export formats include PDF and Markdown. Format selection is pending.', 20, 492, 320);

  const preview = panel(body, 'Report preview', 376, 0, 752, 406);
  action(preview, 'Export…', 614, 12, 118);
  detail(preview, 'May service performance', 'Illustrative executive report · ' + SAMPLE + ' · ' + PERIOD, 65);
  table(preview, 'Performance summary', 20, 128, 712, ['Metric', 'April', 'May', 'Evidence'], [
    ['Overall SLA attainment', '90%', '78%', 'E1'], ['North SLA attainment', '92%', '68%', 'E2'],
  ], [.44, .18, .18, .2], 38);
  detail(preview, 'Recommended action', 'Start with North queue review. Staffing information is required to test capacity explanations [E0].', 269);
  const saved = panel(body, 'Existing reports', 376, 422, 752, 178);
  table(saved, 'Saved reports', 20, 56, 712, ['Report', 'Period', 'State'], [
    ['May service performance', 'May 2026', 'Draft'], ['April service baseline', 'Apr 2026', 'Completed'],
  ], [.55, .23, .22], 33);
}

function settings(body) {
  const nav = panel(body, 'Settings categories', 0, 0, 272, 560);
  ['General', 'AI Configuration', 'Local Storage', 'Cloud Connections', 'Privacy and Security', 'About']
    .forEach((name, index) => {
      const item = surface(nav, name, 20, 58 + index * 53, 232, 40, index === 1 ? C.active : C.shell);
      label(item, name, 12, 10, 13, index === 1 ? C.link : C.text);
    });
  const ai = panel(body, 'AI Configuration', 288, 0, 840, 226);
  field(ai, 'Preferred provider', 'Ollama', 20, 56, 228, true);
  status(ai, 'Disconnected', 270, 82);
  detail(ai, 'Configurable providers', 'Ollama for local AI and OpenAI for hosted AI. Core analytics work without either connection.', 128);
  action(ai, 'Configure AI connection', 612, 171, 208, true);
  const local = panel(body, 'Local Storage', 288, 242, 412, 144);
  detail(local, 'Workspace storage', 'Keep original datasets and derived copies in the local workspace.', 54);
  const cloud = panel(body, 'Cloud Connections', 716, 242, 412, 144);
  detail(cloud, 'Google Drive · Optional future integration', 'The core application works with local files.', 54);
  const privacy = panel(body, 'Privacy and Security', 288, 402, 412, 158);
  detail(privacy, 'Provider data', 'Review what is sent before using a hosted provider.', 54);
  const about = panel(body, 'About', 716, 402, 412, 158);
  detail(about, 'AI Business Analyst', 'Local-first business analytics by Nilsankar’s Lab.', 54);
}

function connection(body) {
  const background = panel(body, 'AI Configuration', 0, 0, 1128, 545,
    'Open this panel from the configuration icon in the sidebar AI Connection card.');
  const overlay = surface(background, 'Sidebar AI Connection flyout', 0, 86, 480, 408);
  place(iconTile(overlay, 'Connection', 'plug', 36), 20, 18);
  label(overlay, 'AI Connection', 68, 16, 18, C.text, 'strong');
  status(overlay, 'Disconnected', 68, 42);
  label(overlay, 'Provider', 20, 84, 12, C.muted, 'medium');
  action(overlay, 'Ollama · Selected', 20, 106, 208);
  action(overlay, 'OpenAI', 244, 106, 216);
  field(overlay, 'Ollama endpoint · Ollama only', 'http://localhost:11434', 20, 154, 440);
  field(overlay, 'OpenAI API key · OpenAI only', '••••••••••••••••', 20, 222, 440);
  action(overlay, 'Test Connection', 20, 310, 152);
  action(overlay, 'Save Configuration', 190, 310, 190, true);
  action(overlay, 'Connect', 20, 356, 152);
  const disconnect = action(overlay, 'Disconnect', 190, 356, 152);
  disconnect.name = 'Action / Disconnect (disabled while disconnected)';
  disconnect.opacity = .55;
  const context = panel(background, 'Provider behavior', 512, 86, 582, 199);
  detail(context, 'Ollama', 'Use the endpoint field to reach a local Ollama instance.', 50);
  detail(context, 'OpenAI', 'Use the masked key field for the hosted provider.', 118);
}


function makeCollapsedSidebar(root) {
  const rail = box(root, 'Shell / Collapsed Sidebar', 72, HEIGHT, C.shell);
  place(iconTile(rail, 'Product mark', 'logo', 32), 20, 20);
  const expand = surface(rail, 'Expand sidebar', 16, 68, 40, 36);
  const arrow = icon(expand, 'Expand sidebar icon', 'collapse', C.link, 18);
  arrow.rotation = 180;
  place(arrow, 29, 27);
  let y = 124;
  for (const [group, items] of NAVIGATION_GROUPS) {
    const section = place(flow(box(rail, group, 40, items.length * 42 - 4), 'VERTICAL', 4), 16, y);
    for (const [name, symbol] of items) {
      const active = name === 'Analytics Studio';
      const item = box(section, name, 40, 38, active ? C.active : null, 8);
      place(icon(item, name + ' icon', symbol, active ? C.link : C.muted), 11, 10);
    }
    y += items.length * 42 + 12;
  }
  const channel = surface(rail, 'AI Connection / Disconnected', 16, 828, 40, 40);
  place(icon(channel, 'AI Connection', 'plug'), 11, 11);
  place(dot(channel, 'Disconnected', C.warning), 29, 7);
}

function retitleHeader(header, group, title) {
  const crumb = header.children.find(node => node.name === 'Breadcrumb');
  const labels = crumb.children.filter(node => node.type === 'TEXT');
  labels[0].characters = group;
  labels[1].characters = title;
}

function setActiveNavigation(sidebar, active) {
  const navigation = sidebar.children.find(node => node.name === 'Navigation');
  for (const group of navigation.children) {
    for (const row of group.children) {
      const caption = row.children.find(node => node.name === 'Label');
      if (!caption) continue;
      const selected = row.name === active;
      row.fills = selected ? paint(C.active) : [];
      caption.fills = paint(selected ? C.text : C.muted);
      const glyph = row.children.find(node => node.name === row.name + ' icon');
      for (const vector of glyph.findAll(node => node.type === 'VECTOR')) {
        if (vector.fills.length) vector.fills = paint(selected ? C.link : C.muted);
        if (vector.strokes.length) vector.strokes = paint(selected ? C.link : C.muted);
      }
    }
  }
}

function makeM3(root, masters, screen) {
  const [key, title, group, render] = screen;
  const width = key === 'collapsed' ? 72 : SIDEBAR;
  if (key === 'collapsed') {
    makeCollapsedSidebar(root);
    const header = place(box(root, 'Shell / Expanded workspace header', WIDTH - width, HEADER, C.shell), width, 0);
    fillHeader(header);
    retitleHeader(header, group, 'Analytics Studio');
  } else {
    const sidebar = instance(root, masters[0], 'Sidebar', 0, 0);
    setActiveNavigation(sidebar, key === 'ai-connection' ? 'Settings' : title);
    const connection = sidebar.children.find(node => node.name === 'AI Connection');
    if (key === 'ai-connection') connection.strokes = paint(C.link);
    if (key === 'consultant') {
      connection.children.find(node => node.name === 'Connection state').characters = 'Connected · Ollama';
      connection.children.find(node => node.name === 'Disconnected indicator').fills = paint(C.success);
    }
    retitleHeader(instance(root, masters[1], 'Header', SIDEBAR, 0), group, title);
  }
  const x = width + 32;
  const bodyWidth = WIDTH - x - 32;
  label(root, key === 'collapsed' ? 'Analytics Studio' : title, x, 88, 36, C.text, 'strong');
  label(root, key === 'settings' || key === 'ai-connection'
    ? 'Illustrative workspace configuration'
    : SAMPLE + '  ·  ' + PERIOD + '  ·  Illustrative data', x, 141, 13, C.muted);
  const body = place(box(root, title + ' content', bodyWidth, 608), x, 182);
  render(body, masters);
  makeFooter(root, x, bodyWidth);
}

function findRoles(page) {
  const roles = new Map();
  for (const node of page.findAll(candidate => candidate.type === 'FRAME' && candidate.getPluginData(MARKER))) {
    const role = node.getPluginData(MARKER);
    if (!roles.has(role)) roles.set(role, node);
  }
  return roles;
}

function canvasEdge(page) {
  const edge = page.children.reduce((right, node) => {
    const bounds = node.absoluteBoundingBox;
    return bounds ? Math.max(right, bounds.x + bounds.width) : right;
  }, 0);
  return page.children.length ? Math.ceil((edge + 96) / 8) * 8 : 0;
}

const MASTER_NAMES = [
  'Shell / Sidebar', 'Shell / Header', 'Button / New Analysis', 'Button / Explore Sample Dataset',
];

function mastersIn(library) {
  const masters = MASTER_NAMES.map(name => library.children.find(node => node.type === 'COMPONENT' && node.name === name));
  if (masters.some(master => !master)) throw new Error('Restore the four named masters in the component library.');
  return masters;
}

async function loadMasterFonts(masters) {
  const families = new Map();
  for (const master of masters.slice(0, 2)) {
    for (const node of master.findAll(child => child.type === 'TEXT' && child.characters.length)) {
      for (const font of node.getRangeAllFontNames(0, node.characters.length)) {
        families.set(font.family + ' / ' + font.style, font);
      }
    }
  }
  await Promise.all([...families.values()].map(font => figma.loadFontAsync(font)));
}

function createLibrary(page, x, created) {
  const library = box(page, 'AI Business Analyst / Component Library', 1512, 980, C.background, 12, C.border);
  created.push(library);
  place(library, x, 0);
  place(text(library, 'Library title', 'Shell and action components', 16, 22, C.text, 'strong'), 24, 16);
  makeSidebar(library);
  makeHeader(library);
  makeButton(library, 'New Analysis', 'plus', 158, true, 296);
  makeButton(library, 'Explore Sample Dataset', 'book', 216, false, 470);
  library.setPluginData(MARKER, 'library');
  return library;
}

function canvasGroup([key, , group]) {
  return key === 'ai-connection' || key === 'collapsed' ? 'States' : group;
}

async function run() {
  const created = [];
  try {
    const page = figma.currentPage;
    const requested = ['home', 'library', ...SCREENS.map(([key]) => key)];
    let roles = findRoles(page);
    if (requested.every(key => roles.has(key))) {
      figma.closePlugin('Home, the component library and all M3 screens already exist on this page.');
      return;
    }
    fonts = await loadFonts();
    const priorLibrary = roles.get('library');
    if (priorLibrary) await loadMasterFonts(mastersIn(priorLibrary));
    if (figma.currentPage !== page) throw new Error('The active page changed. Run again on the intended page.');
    roles = findRoles(page);
    if (roles.get('library') !== priorLibrary) throw new Error('The component library changed. Run again on this page.');

    const start = canvasEdge(page);
    const library = priorLibrary || createLibrary(page, start + (roles.has('home') ? 0 : WIDTH + 96), created);
    const masters = mastersIn(library);
    if (!roles.has('home')) {
      const home = box(page, 'AI Business Analyst / Home', WIDTH, HEIGHT, C.background);
      created.push(home);
      place(home, start, 0);
      makeHome(home, ...masters);
      home.setPluginData(MARKER, 'home');
    }

    const gridX = canvasEdge(page);
    const missing = SCREENS.filter(([key]) => !roles.has(key));
    let firstScreen;
    const groups = [...new Set(missing.map(canvasGroup))];
    groups.forEach((group, row) => {
      missing.filter(screen => canvasGroup(screen) === group).forEach((screen, column) => {
        const [key, title] = screen;
        const frame = box(page, 'AI Business Analyst / ' + title, WIDTH, HEIGHT, C.background);
        created.push(frame);
        place(frame, gridX + column * (WIDTH + 96), row * (HEIGHT + 96));
        makeM3(frame, masters, screen);
        frame.setPluginData(MARKER, key);
        firstScreen ||= frame;
      });
    });

    const target = firstScreen || created[0] || library;
    page.selection = [target];
    figma.viewport.scrollAndZoomIntoView([target]);
    figma.closePlugin('Created ' + missing.length + ' M3 screen(s) and state(s).');
  } catch (error) {
    for (const node of created.reverse()) node.remove();
    console.error(error);
    figma.closePlugin('Design generation failed: ' + (error.message || String(error)));
  }
}

run();
