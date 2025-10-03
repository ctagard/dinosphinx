/**
 * Main API documentation component
 */

import React from 'react';
import Layout from '@theme/Layout';
import { useLocation } from '@docusaurus/router';
import styles from './styles.module.css';

export default function ApiDoc({ apiConfig }) {
  const location = useLocation();

  return (
    <Layout
      title="API Documentation"
      description="Python API Reference Documentation"
    >
      <div className={styles.apiContainer}>
        <main className={styles.apiMain}>
          <h1>API Documentation</h1>
          <p>
            This documentation was generated from Python source code using Sphinx
            and converted to Docusaurus format with dinosphinx.
          </p>

          <div className={styles.apiContent}>
            {/* API content will be rendered here */}
            <p>Navigate using the sidebar to explore the API documentation.</p>
          </div>
        </main>
      </div>
    </Layout>
  );
}