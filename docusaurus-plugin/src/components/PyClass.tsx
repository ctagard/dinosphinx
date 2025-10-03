import React from 'react';
import CodeBlock from '@theme/CodeBlock';

type Param = { name: string; type?: string; desc?: string; text?: string };
type Returns = { type?: string; desc?: string; text?: string };
type Raises = { type?: string; desc?: string; text?: string };

type ApiItem = {
  kind: 'class' | 'exception' | 'function' | 'method' | 'property' | 'attribute' | 'data';
  qualname: string;
  signature?: string;
  parameters?: Param[];
  docstring?: string;
  returns?: Returns[];
  raises?: Raises[];
  members?: ApiItem[];
};

type ApiPage = { title: string; items: ApiItem[] };
type ApiBundle = { pages: ApiPage[] };

function KV({ name, type, desc }: { name: string; type?: string; desc?: string }) {
  const head = type ? `${name} : ${type}` : name;
  return (
    <div style={{ margin: '.35rem 0 .75 rem' }}>
      <div style={{ fontFamily: 'var(--ifm-font-family-monospace)', whiteSpace: 'pre-wrap' }}>
        <code>{head}</code>
      </div>
      {desc ? <div style={{ marginLeft: '1.75rem', marginTop: '.15rem' }}>{desc}</div> : null}
    </div>
  );
}

function SectionFrame({
  title,
  children,
  padded = true,
}: {
  title: string;
  children: React.ReactNode;
  padded?: boolean;
}) {
  return (
    <section
      aria-label={title}
      style={{
        padding: padded ? '.5rem .8rem' : 0,
        margin: '1rem 0',
      }}
    >
      <div
        style={{
          fontWeight: 600,
          marginBottom: '.25rem',
          background: 'var(--ifm-background-surface-color, transparent)',
        }}
      >
        {title}:
      </div>
      {children}
    </section>
  );
}

function ParamBox({ title, params }: { title: string; params?: Param[] }) {
  if (!params || params.length === 0) return null;
  return (
    <SectionFrame title={title}>
      {params.map((p) => (
        <KV key={p.name} name={p.name} type={p.type} desc={p.desc ?? p.text} />
      ))}
    </SectionFrame>
  );
}

function ReturnsBox({ title, returns }: { title: string; returns?: Returns[] }) {
  if (!returns || returns.length === 0) return null;
  return (
    <SectionFrame title={title}>
      {returns.map((p, i) => (
        <KV key={p.type || i} name={p.type || 'return'} type={p.type} desc={p.desc ?? p.text} />
      ))}
    </SectionFrame>
  );
}

function RaisesBox({ title, raises }: { title: string; raises?: Raises[] }) {
  if (!raises || raises.length === 0) return null;
  return (
    <SectionFrame title={title}>
      {raises.map((p, i) => (
        <KV key={p.type || i} name={p.type || ''} desc={p.desc ?? p.text} />
      ))}
    </SectionFrame>
  );
}

function AttrBox({ attrs }: { attrs: ApiItem[] }) {
  if (!attrs || attrs.length === 0) return null;
  return (
    <SectionFrame title="Attributes">
      {attrs.map((a) => (
        <KV
          key={a.qualname}
          name={a.qualname.split('.').pop() || a.qualname}
          type={a.returns}
          desc={a.docstring}
        />
      ))}
    </SectionFrame>
  );
}

function MethodCard({ m }: { m: ApiItem }) {
  return (
    <div style={{ margin: '1rem 0' }}>
      <CodeBlock language="python">
        {m.signature || m.qualname.split('.').pop() || m.qualname}
      </CodeBlock>
      {m.docstring ? (
        <div style={{ marginLeft: '1.75rem', marginTop: '.15rem' }}>{m.docstring}</div>
      ) : null}

      <ParamBox title="Parameters" params={m.parameters} />
      <ReturnsBox title="Returns" returns={m.returns} />
      <RaisesBox title="Raises" raises={m.raises} />
    </div>
  );
}

function ClassCard({ cls }: { cls: ApiItem }) {
  const attrs = (cls.members || []).filter((m) =>
    ['property', 'attribute', 'data'].includes(m.kind)
  );
  const methods = (cls.members || []).filter((m) => m.kind === 'method');

  return (
    <article
      id={cls.qualname}
      style={{
        padding: '1rem',
        margin: '1rem 0',
      }}
    >
      <header>
        {cls.signature ? <CodeBlock language="python">{cls.signature}</CodeBlock> : null}
      </header>

      <div style={{ marginLeft: '2.4 rem' }}>
        {cls.docstring ? <div style={{ margin: '.5rem 0 1rem 1rem' }}>{cls.docstring}</div> : null}

        <ParamBox title="Parameters" params={cls.parameters} />
        <AttrBox attrs={attrs} />

        {methods.length > 0 && (
          <SectionFrame title="Methods" padded={false}>
            <div style={{ marginLeft: '.8rem' }}>
              {methods.map((m) => (
                <MethodCard key={m.qualname} m={m} />
              ))}
            </div>
          </SectionFrame>
        )}
      </div>
    </article>
  );
}

const demo: ApiBundle = {
  pages: [
    {
      title: 'my_module',
      items: [
        {
          kind: 'class',
          qualname: 'mymodule.Widget',
          signature: '(name: str, size: int = 0)',
          parameters: [
            { name: 'name', type: 'str', desc: 'Name of the widget.' },
            { name: 'size', type: 'int', desc: 'Size of the widget (default 0).' },
          ],
          docstring: 'A widget that demonstrates grouping methods under a class.',
          members: [
            {
              kind: 'property',
              qualname: 'my_module.Widget.size',
              docstring: 'The current size of the widget',
            },
            {
              kind: 'method',
              qualname: 'my_module.Widget.open',
              signature: '(path: str) -> None',
              docstring: 'Open the widget from a file',
              parameters: [{ name: 'path', type: 'str', desc: 'Path to a file.' }],
              returns: [{ type: 'None' }],
              raises: [{ type: 'FileNotFoundError', desc: 'if the path does not exist' }],
            },
          ],
        },
      ],
    },
  ],
};

export default function ModulePage({ bundle }: { bundle?: ApiBundle }) {
  const b = bundle ?? demo;
  const page = b.pages[0];
  const classes = page.items.filter((i) => i.kind === 'class' || i.kind === 'exception');
  const functions = page.items.filter((i) => i.kind === 'function');

  return (
    <div>
      <h1>{page.title}</h1>
      {classes.map((cls) => (
        <ClassCard key={cls.qualname} cls={cls} />
      ))}
    </div>
  );
}
