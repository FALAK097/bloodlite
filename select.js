// Closed grammar. Only reconstructed SELECTs reach Blood's plan check.
function foldIdentifier(value) {
  // Match SQLite ASCII case folding without conflating distinct Unicode names.
  return value.replace(/[A-Z]/g, (c) => c.toLowerCase())
}
function readSelect(input, catalog, skip = 0, exporting = false) {
  const bad = (why = 'Unsupported SELECT syntax') => {
    throw new SyntaxError(why)
  }
  if (typeof input !== 'string' || input.length > 8192 || input.includes('\0'))
    bad('Use up to 8192 characters')
  const tokens = [],
    pattern =
      /\s+|"(?:[^"]|"")*"|'(?:[^']|'')*'|[a-zA-Z_][a-zA-Z0-9_]*|\d+(?:\.\d+)?|<=|>=|<>|!=|[(),;.*=<>+\-/%]/gy
  let pos = 0
  while (pos < input.length) {
    const m = pattern.exec(input)
    if (!m || tokens.length > 1024) bad('Invalid token or query too long')
    pos = pattern.lastIndex
    if (m[0].trim()) tokens.push(m[0])
  }
  let i = 0,
    depth = 0
  const peek = () => tokens[i] || ''
  const take = (x) => peek().toUpperCase() === x && !!++i
  const need = (x) => {
    if (!take(x)) bad('Expected ' + x + ' at token ' + (i + 1))
  }
  const quote = (s) => '"' + s.replaceAll('"', '""') + '"'
  function name() {
    const t = peek()
    if (!/^[a-zA-Z_"]/.test(t)) bad('Expected identifier at token ' + (i + 1))
    i++
    return t.startsWith('"') ? t.slice(1, -1).replaceAll('""', '"') : t
  }
  const list = (fn) => {
    const out = [fn()]
    while (take(',')) out.push(fn())
    return out.join(', ')
  }
  const alias = () => (take('AS') ? ' AS ' + quote(name()) : '')
  const functions = new Set(
    'COUNT MIN MAX SUM AVG TOTAL ABS ROUND LENGTH LOWER UPPER TRIM SUBSTR INSTR COALESCE IFNULL NULLIF TYPEOF JSON_EXTRACT JSON_TYPE ROW_NUMBER RANK DENSE_RANK'.split(
      ' ',
    ),
  )
  const order = () =>
    list(() => expr() + (take('DESC') ? ' DESC' : take('ASC') ? ' ASC' : ''))
  function atom() {
    if (++depth > 20) bad('Nesting limit reached')
    const result = term()
    depth--
    return result
  }
  function term() {
    if (take('(')) {
      const value = expr()
      need(')')
      return '(' + value + ')'
    }
    if (take('NULL')) return 'NULL'
    if (take('*')) return '*'
    if (take('-')) {
      if (!/^\d/.test(peek())) bad()
      return '-' + tokens[i++]
    }
    if (/^\d/.test(peek())) return tokens[i++]
    if (peek().startsWith("'")) return tokens[i++]
    const id = name()
    if (take('(')) {
      const fn = id.toUpperCase()
      if (!functions.has(fn)) bad('Function outside the read-only subset')
      let call = fn + '('
      if (!take(')')) {
        if (take('DISTINCT')) call += 'DISTINCT '
        call += list(expr)
        need(')')
      }
      call += ')'
      if (take('OVER')) {
        need('(')
        call += ' OVER ('
        if (take('PARTITION')) {
          need('BY')
          call += 'PARTITION BY ' + list(expr) + ' '
        }
        if (take('ORDER')) {
          need('BY')
          call += 'ORDER BY ' + order()
        }
        need(')')
        call += ')'
      }
      return call
    }
    return (
      quote(id) + (take('.') ? '.' + (take('*') ? '*' : quote(name())) : '')
    )
  }
  function expr() {
    let text = atom()
    while (peek()) {
      if (take('IS')) {
        text += take('NOT') ? ' IS NOT NULL' : ' IS NULL'
        need('NULL')
        continue
      }
      if (take('IN')) {
        need('(')
        text +=
          ' IN (' +
          (peek().toUpperCase() === 'SELECT' ? select() : list(atom)) +
          ')'
        need(')')
        continue
      }
      const op = peek().toUpperCase()
      if (
        ![
          'AND',
          'OR',
          'LIKE',
          '=',
          '!=',
          '<>',
          '<',
          '>',
          '<=',
          '>=',
          '+',
          '-',
          '*',
          '/',
          '%',
        ].includes(op)
      )
        break
      i++
      text += ' ' + op + ' ' + atom()
    }
    return text
  }
  const tables = new Map(
    catalog.filter((r) => r[2]).map((r) => [foldIdentifier(r[0]), r[0]]),
  )
  function table() {
    const id = tables.get(foldIdentifier(name()))
    if (!id) bad('Choose a supported table in the sidebar')
    return quote(id) + alias()
  }
  let nesting = 0
  function select() {
    if (++nesting > 5) bad('Subquery limit reached')
    need('SELECT')
    let sql =
      'SELECT ' +
      (take('DISTINCT') ? 'DISTINCT ' : '') +
      list(() => expr() + alias())
    if (take('FROM')) {
      sql += ' FROM ' + table()
      let joins = 0
      while (['JOIN', 'LEFT', 'INNER'].includes(peek().toUpperCase())) {
        if (++joins > 4) bad('Use up to four joins')
        const type = take('LEFT') ? ' LEFT' : take('INNER') ? ' INNER' : ''
        need('JOIN')
        sql += type + ' JOIN ' + table()
        need('ON')
        sql += ' ON ' + expr()
      }
    }
    if (take('WHERE')) sql += ' WHERE ' + expr()
    if (take('GROUP')) {
      need('BY')
      sql += ' GROUP BY ' + list(expr)
    }
    if (take('HAVING')) sql += ' HAVING ' + expr()
    if (take('ORDER')) {
      need('BY')
      sql += ' ORDER BY ' + order()
    }
    nesting--
    return sql
  }
  let sql
  if (take('WITH')) {
    const id = name()
    if (tables.has(foldIdentifier(id))) bad('Use a unique CTE name')
    need('AS')
    need('(')
    const inner = select()
    need(')')
    tables.set(foldIdentifier(id), id)
    sql =
      'SELECT * FROM (WITH ' +
      quote(id) +
      ' AS (' +
      inner +
      ') ' +
      select() +
      ')'
  } else sql = select()
  const integer = () => {
    if (!/^\d{1,7}$/.test(peek())) bad('Use a non-negative integer')
    return Number(tokens[i++])
  }
  const limit = take('LIMIT') ? integer() : 10000,
    offset = take('OFFSET') ? integer() : 0
  take(';')
  if (peek()) bad('Unexpected token ' + (i + 1) + '. Run one SELECT at a time.')
  if (
    !Number.isInteger(skip) ||
    skip < 0 ||
    skip > 10000 ||
    limit > 10000 ||
    offset > 5000000
  )
    bad('Use LIMIT up to 10,000 and OFFSET up to 5,000,000')
  const start = exporting ? 0 : skip
  return (
    sql +
    ' LIMIT ' +
    Math.max(0, Math.min(limit - start, exporting ? 5001 : 101)) +
    ' OFFSET ' +
    (offset + start)
  )
}
