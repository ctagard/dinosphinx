/**
 * Component for rendering Python class documentation
 */

import React from 'react';
import clsx from 'clsx';
import CodeBlock from '@theme/CodeBlock';
import styles from './PythonClass.module.css';

export function PythonClass({ classData }) {
  const {
    name,
    signature,
    docstring,
    bases = [],
    methods = [],
    attributes = [],
    decorators = [],
    isAbstract,
    isException,
  } = classData;

  return (
    <div className={styles.classContainer}>
      <h2 className={styles.className}>
        {name}
        {isAbstract && <span className={clsx(styles.badge, styles.badgeAbstract)}>abstract</span>}
        {isException && <span className={clsx(styles.badge, styles.badgeException)}>exception</span>}
      </h2>

      {/* Class signature */}
      <div className={styles.signature}>
        <CodeBlock language="python">
          {decorators.map(d => `@${d}\n`).join('')}
          {`class ${name}${bases.length > 0 ? `(${bases.join(', ')})` : ''}:`}
        </CodeBlock>
      </div>

      {/* Docstring */}
      {docstring && (
        <div className={styles.docstring}>
          <p>{docstring}</p>
        </div>
      )}

      {/* Inheritance */}
      {bases.length > 0 && (
        <div className={styles.section}>
          <h3>Inheritance</h3>
          <div className={styles.inheritanceTree}>
            {bases.map((base, idx) => (
              <div key={idx} className={styles.baseClass}>
                └── {base}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Attributes */}
      {attributes.length > 0 && (
        <div className={styles.section}>
          <h3>Attributes</h3>
          <div className={styles.attributeList}>
            {attributes.map((attr, idx) => (
              <AttributeItem key={idx} attribute={attr} />
            ))}
          </div>
        </div>
      )}

      {/* Methods */}
      {methods.length > 0 && (
        <div className={styles.section}>
          <h3>Methods</h3>
          <div className={styles.methodList}>
            {methods.map((method, idx) => (
              <MethodItem key={idx} method={method} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function AttributeItem({ attribute }) {
  const { name, type, description, value } = attribute;

  return (
    <div className={styles.attributeItem}>
      <div className={styles.attributeHeader}>
        <span className={styles.attributeName}>{name}</span>
        {type && <span className={styles.attributeType}>: {type}</span>}
        {value && <span className={styles.attributeValue}> = {value}</span>}
      </div>
      {description && (
        <div className={styles.attributeDescription}>{description}</div>
      )}
    </div>
  );
}

function MethodItem({ method }) {
  const {
    name,
    signature,
    docstring,
    parameters = [],
    returns,
    isStatic,
    isClassmethod,
    isProperty,
    isAbstract,
    decorators = [],
  } = method;

  return (
    <div className={styles.methodItem}>
      <div className={styles.methodHeader}>
        <span className={styles.methodName}>{name}</span>
        {isStatic && <span className={clsx(styles.badge, styles.badgeStatic)}>static</span>}
        {isClassmethod && <span className={clsx(styles.badge, styles.badgeClassMethod)}>classmethod</span>}
        {isProperty && <span className={clsx(styles.badge, styles.badgeProperty)}>property</span>}
        {isAbstract && <span className={clsx(styles.badge, styles.badgeAbstract)}>abstract</span>}
      </div>

      {signature && (
        <div className={styles.methodSignature}>
          <CodeBlock language="python">
            {decorators.map(d => `@${d}\n`).join('')}
            {`def ${name}${signature}:`}
          </CodeBlock>
        </div>
      )}

      {docstring && (
        <div className={styles.methodDocstring}>{docstring}</div>
      )}

      {parameters.length > 0 && (
        <div className={styles.parameters}>
          <strong>Parameters:</strong>
          <ul>
            {parameters.map((param, idx) => (
              <li key={idx}>
                <span className={styles.paramName}>{param.name}</span>
                {param.type && <span className={styles.paramType}> ({param.type})</span>}
                {param.description && <span> - {param.description}</span>}
                {param.default && <span className={styles.paramDefault}> = {param.default}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}

      {returns && (
        <div className={styles.returns}>
          <strong>Returns:</strong>
          {returns.type && <span className={styles.returnType}> {returns.type}</span>}
          {returns.description && <span> - {returns.description}</span>}
        </div>
      )}
    </div>
  );
}

export default PythonClass;