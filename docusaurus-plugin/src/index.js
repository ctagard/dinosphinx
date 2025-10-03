/**
 * Docusaurus plugin for Python API documentation
 */

const path = require('path');
const fs = require('fs').promises;

module.exports = function dinosphinxPlugin(context, options) {
  const {
    apiPath = './api',
    routeBasePath = 'api',
    sidebarPath,
    theme = {},
    remarkPlugins = [],
    rehypePlugins = [],
  } = options;

  return {
    name: '@dinosphinx/docusaurus-plugin-python-api',

    getThemePath() {
      return path.resolve(__dirname, './theme');
    },

    getTypeScriptThemePath() {
      return path.resolve(__dirname, '../src/theme');
    },

    async contentLoaded({ content, actions }) {
      const { createData, addRoute } = actions;

      // Load API configuration if exists
      const configPath = path.join(apiPath, 'dinosphinx.config.json');
      let apiConfig = {};

      try {
        const configContent = await fs.readFile(configPath, 'utf-8');
        apiConfig = JSON.parse(configContent);
      } catch (err) {
        // Config file is optional
        console.log('No dinosphinx config found, using defaults');
      }

      // Create data for theme components
      const apiConfigData = await createData(
        'api-config.json',
        JSON.stringify(apiConfig)
      );

      // Load sidebar if exists
      let sidebar = {};
      if (sidebarPath || await fileExists(path.join(apiPath, 'sidebar.json'))) {
        const sidebarFile = sidebarPath || path.join(apiPath, 'sidebar.json');
        try {
          const sidebarContent = await fs.readFile(sidebarFile, 'utf-8');
          sidebar = JSON.parse(sidebarContent);
        } catch (err) {
          console.warn('Could not load sidebar configuration:', err);
        }
      }

      // Add custom routes for API pages
      addRoute({
        path: `/${routeBasePath}`,
        component: '@theme/ApiDoc',
        exact: false,
        modules: {
          apiConfig: apiConfigData,
        },
        sidebar: sidebar.apiSidebar || [],
      });
    },

    async postBuild({ outDir }) {
      // Copy any static assets if needed
      const staticDir = path.join(__dirname, '../static');

      try {
        await copyDir(staticDir, path.join(outDir, 'api-static'));
      } catch (err) {
        // Static directory is optional
      }
    },

    configureWebpack(config, isServer, utils) {
      return {
        resolve: {
          alias: {
            '@dinosphinx/components': path.resolve(__dirname, './components'),
          },
        },
      };
    },

    injectHtmlTags() {
      return {
        headTags: [
          {
            tagName: 'link',
            attributes: {
              rel: 'stylesheet',
              href: '/api-static/styles.css',
            },
          },
        ],
      };
    },
  };
};

async function fileExists(filePath) {
  try {
    await fs.access(filePath);
    return true;
  } catch {
    return false;
  }
}

async function copyDir(src, dest) {
  await fs.mkdir(dest, { recursive: true });
  const entries = await fs.readdir(src, { withFileTypes: true });

  for (const entry of entries) {
    const srcPath = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);

    if (entry.isDirectory()) {
      await copyDir(srcPath, destPath);
    } else {
      await fs.copyFile(srcPath, destPath);
    }
  }
}