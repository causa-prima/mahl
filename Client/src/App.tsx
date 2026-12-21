import { Navigate } from 'react-router'
import type { RouteObject } from 'react-router'
import NotFoundPage from './pages/NotFoundPage'
import IngredientsPage from './pages/IngredientsPage'
import RecipesPage from './pages/RecipesPage'
import CreateRecipePage from './pages/CreateRecipePage'
import RecipeDetailPage from './pages/RecipeDetailPage'
import PlannedRecipesPage from './pages/PlannedRecipesPage'
import ShoppingListPage from './pages/ShoppingListPage'
import AppLayout from './components/AppLayout'
import {
  ingredientsPath, newRecipePath, plannedRecipesPath, recipeDetailRoute, recipesPath, shoppingListPath,
} from './routes'

// ADR-S151-1: die Routentabelle für den Data-Router; main.tsx baut daraus den Browser-Router, Tests den Memory-Router.
export const appRoutes: RouteObject[] = [
  {
    element: <AppLayout />,
    children: [
      // Übergangsregel: bis zur Startseite (US-001) öffnet die Anwendung die Rezept-Liste.
      { index: true, element: <Navigate to={recipesPath} replace /> },
      { path: ingredientsPath, element: <IngredientsPage /> },
      { path: recipesPath, element: <RecipesPage /> },
      { path: newRecipePath, element: <CreateRecipePage /> },
      { path: recipeDetailRoute, element: <RecipeDetailPage /> },
      { path: plannedRecipesPath, element: <PlannedRecipesPage /> },
      { path: shoppingListPath, element: <ShoppingListPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]
