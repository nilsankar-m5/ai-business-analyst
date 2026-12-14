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

function makeSidebar(library) {
  const sidebar = component(library, 'Shell / Sidebar', SIDEBAR, HEIGHT, C.shell, 24, 56);
  place(iconTile(sidebar, 'Product mark', 'logo', 32), 20, 20);
  place(text(sidebar, 'Product name', 'AI Business Analyst', 14, 20, C.text, 'strong'), 62, 26);
  place(icon(sidebar, 'Collapse sidebar', 'collapse', C.muted, 16), 212, 28);

  const groups = [
    ['WORKSPACE', [['Home', 'home'], ['Data Import', 'upload'], ['Data Explorer', 'data'],
      ['Data Quality', 'quality'], ['Analytics Studio', 'chart']]],
    ['INTELLIGENCE', [['AI Insights', 'spark'], ['Root Cause', 'branch'], ['Risk Assessment', 'risk'],
      ['Opportunities', 'trend'], ['AI Consultant', 'chat']]],
    ['MANAGEMENT', [['Reports', 'report'], ['Settings', 'settings']]],
  ];
  const navigation = place(flow(box(sidebar, 'Navigation', 216, 566), 'VERTICAL', 20), 16, 88);
  for (const [label, items] of groups) {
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
  const crumb = place(flow(box(header, 'Breadcrumb', 320, 32), 'HORIZONTAL', 10), 32, 16);
  crumb.counterAxisAlignItems = 'CENTER';
  text(crumb, 'Workspace', 'Workspace', 13, 18, C.muted, 'medium');
  icon(crumb, 'Breadcrumb separator', 'chevron', C.muted, 14);
  text(crumb, 'Current page', 'Home', 13, 18, C.text, 'strong');
  const control = place(box(header, 'Settings control', 36, 36, C.panel, 8, C.border), 1124, 14);
  place(icon(control, 'Settings icon', 'settings'), 9, 9);
  place(box(header, 'Header divider', WIDTH - SIDEBAR, 1, C.border), 0, HEADER - 1);
  return header;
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

  const footer = place(box(root, 'Initiative footer', 1128, 65), 280, 811);
  box(footer, 'Footer divider', 1128, 1, C.border);
  place(text(footer, 'Initiative', "An initiative of Nilsankar's Lab", 12, 18, C.muted, 'medium'), 0, 16);
  place(text(footer, 'Tagline', 'Explore. Experiment. Discover.', 12, 18, C.muted), 0, 36);
  const site = text(footer, 'Website', 'https://nilsankar.vercel.app/', 12, 18, C.link);
  place(site, footer.width - site.width, 16);
}

async function run() {
  const created = [];
  try {
    const page = figma.currentPage;
    const existing = page.findOne(node => node.type === 'FRAME' && node.getPluginData(MARKER) === 'home');
    if (existing) {
      page.selection = [existing];
      figma.viewport.scrollAndZoomIntoView([existing]);
      figma.closePlugin('The Home design already exists on this page. Selected the existing frame.');
      return;
    }

    fonts = await loadFonts();
    if (figma.currentPage !== page) throw new Error('The active page changed. Run again on the intended page.');

    const edge = page.children.reduce((right, node) => {
      const bounds = node.absoluteBoundingBox;
      return bounds ? Math.max(right, bounds.x + bounds.width) : right;
    }, 0);
    const start = page.children.length ? Math.ceil((edge + 96) / 8) * 8 : 0;
    let library = page.findOne(node => node.type === 'FRAME' && node.getPluginData(MARKER) === 'library');
    let masters;
    if (library) {
      masters = ['Shell / Sidebar', 'Shell / Header', 'Button / New Analysis', 'Button / Explore Sample Dataset']
        .map(name => library.children.find(node => node.type === 'COMPONENT' && node.name === name));
      if (masters.some(master => !master)) {
        throw new Error('The existing component library is incomplete. Restore its four named master components to regenerate Home.');
      }
    } else {
      library = box(page, 'AI Business Analyst / Component Library', 1512, 980, C.background, 12, C.border);
      created.push(library);
      place(library, start + WIDTH + 96, 0);
      place(text(library, 'Library title', 'Shell and action components', 16, 22, C.text, 'strong'), 24, 16);
      masters = [
        makeSidebar(library),
        makeHeader(library),
        makeButton(library, 'New Analysis', 'plus', 158, true, 296),
        makeButton(library, 'Explore Sample Dataset', 'book', 216, false, 470),
      ];
      library.setPluginData(MARKER, 'library');
    }

    const home = box(page, 'AI Business Analyst / Home', WIDTH, HEIGHT, C.background);
    created.push(home);
    place(home, start, 0);
    makeHome(home, ...masters);
    home.setPluginData(MARKER, 'home');
    page.selection = [home];
    figma.viewport.scrollAndZoomIntoView([home]);
    figma.closePlugin(created.length === 2
      ? 'Created the editable Home design and its component library.'
      : 'Created the editable Home design using the existing component library.');
  } catch (error) {
    for (const node of created.reverse()) node.remove();
    console.error(error);
    figma.closePlugin('Home generation failed: ' + (error.message || String(error)));
  }
}

run();
