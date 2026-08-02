import React from 'react'
import { render } from '@testing-library/react'
import Skeleton from '../Skeleton.jsx'

test('Skeleton renders and has role status', () => {
  const { getByRole } = render(<Skeleton className="h-10 w-10" />)
  expect(getByRole('status')).toBeTruthy()
})
