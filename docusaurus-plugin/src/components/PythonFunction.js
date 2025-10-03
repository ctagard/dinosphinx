/**
 * Component for rendering Python function documentation
 */

import React from 'react';
import clsx from 'clsx';
import CodeBlock from '@theme/CodeBlock';
import styles from './PythonFunction.module.css';

export function PythonFunction({ functionData }) {
  const {
    name,
    qualifiedName,
    signature,
    docstring,
    parameters = [],
    returns,
    decorators = [],
    isAsync,
    sourceFile,
    sourceLine,
  } = functionData;

  return (
    <div className={styles.functionContainer}>
      <h3 className={styles.functionName}>
        {name}
        {isAsync && <span className={clsx(styles.badge, styles.badgeAsync)}>async</span>}
      </h3>

      {/* Function signature */}
      <div className={styles.signature}>
        <CodeBlock language="python">
          {decorators.map(d => `@${d}\n`).join('')}
          {isAsync ? 'async ' : ''}def {name}{signature || '()'}:
        </CodeBlock>
      </div>

      {/* Docstring */}
      {docstring && (
        <div className={styles.docstring}>
          <p>{docstring}</p>
        </div>
      )}

      {/* Parameters */}
      {parameters.length > 0 && (
        <div className={styles.parametersSection}>
          <h4>Parameters</h4>
          <div className={styles.parameterList}>
            {parameters.map((param, idx) => (
              <ParameterItem key={idx} parameter={param} />
            ))}
          </div>
        </div>
      )}

      {/* Returns */}
      {returns && (
        <div className={styles.returnsSection}>
          <h4>Returns</h4>
          <div className={styles.returnValue}>
            {returns.type && (
              <span className={styles.returnType}>{returns.type}</span>
            )}
            {returns.description && (
              <span className={styles.returnDescription}> - {returns.description}</span>
            )}
          </div>
        </div>
      )}

      {/* Source location */}
      {sourceFile && (
        <div className={styles.sourceLocation}>
          <span className={styles.sourceLabel}>Source:</span>
          <span className={styles.sourceFile}>
            {sourceFile}{sourceLine && `:${sourceLine}`}
          </span>
        </div>
      )}
    </div>
  );
}

function ParameterItem({ parameter }) {
  const { name, type, description, default: defaultValue, optional } = parameter;

  return (
    <div className={styles.parameterItem}>
      <div className={styles.parameterHeader}>
        <span className={styles.paramName}>{name}</span>
        {type && <span className={styles.paramType}>: {type}</span>}
        {optional && <span className={styles.paramOptional}>(optional)</span>}
        {defaultValue && <span className={styles.paramDefault}> = {defaultValue}</span>}
      </div>
      {description && (
        <div className={styles.paramDescription}>{description}</div>
      )}
    </div>
  );
}

export default PythonFunction;