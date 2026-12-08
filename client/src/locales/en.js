export default {
  // Navigation
  nav: {
    overview: "Overview",
    inventory: "Inventory",
    orders: "Orders",
    finance: "Finance",
    demandForecast: "Demand Forecast",
    restocking: "Restocking",
    reports: "Reports",
    companyName: "Catalyst Components",
    subtitle: "Inventory Management System",
  },

  // Theme toggle (labels describe the action the button performs)
  theme: {
    switchToDark: "Switch to dark mode",
    switchToLight: "Switch to light mode",
  },

  // Dashboard
  dashboard: {
    title: "Overview",
    kpi: {
      title: "Key Performance Indicators",
      inventoryTurnover: "Inventory Turnover Rate",
      ordersFulfilled: "Orders Fulfilled",
      orderFillRate: "Order Fill Rate",
      revenue: "Revenue (Orders)",
      revenueYTD: "Revenue (Orders) YTD",
      revenueMTD: "Revenue (Orders) MTD",
      avgProcessingTime: "Avg Processing Time (Days)",
      goal: "Goal",
    },
    summary: {
      title: "Summary",
    },
    orderHealth: {
      title: "Order Health",
      totalOrders: "Total Orders",
      revenue: "Revenue",
      avgOrderValue: "Avg Order Value",
      onTimeRate: "On-Time Rate",
      avgFulfillmentDays: "Avg Fulfillment (Days)",
      total: "Total",
    },
    ordersByMonth: {
      title: "Orders by Month",
    },
    inventoryValue: {
      title: "Inventory Value by Category",
    },
    inventoryShortages: {
      title: "Inventory Shortages",
      noShortages: "No inventory shortages - all orders can be fulfilled!",
      noData: "No inventory data for selected filters",
      orderId: "Order ID",
      sku: "SKU",
      itemName: "Item Name",
      quantityNeeded: "Quantity Needed",
      quantityAvailable: "Quantity Available",
      shortage: "Shortage",
      daysDelayed: "Days Delayed",
      priority: "Priority",
      unitsShort: "units short",
      days: "days",
      actions: "Actions",
      createPO: "Create PO",
      viewPO: "View PO",
    },
    loadFailed: "Failed to load dashboard data: {message}",
    topProducts: {
      title: "Top Products by Revenue",
      sku: "SKU",
      product: "Product",
      category: "Category",
      warehouse: "Warehouse",
      stockStatus: "Stock Status",
      revenue: "Revenue",
      unitsOrdered: "Units Ordered",
      firstOrder: "First Order",
      inStock: "In Stock",
      lowStock: "Low Stock",
    },
  },

  // Inventory
  inventory: {
    title: "Inventory",
    description: "Track and manage all inventory items",
    stockLevels: "Stock Levels",
    skus: "SKUs",
    searchPlaceholder: "Search by item name...",
    clearSearch: "Clear search",
    totalItems: "Total Items",
    totalValue: "Total Value",
    lowStockItems: "Low Stock Items",
    warehouses: "Warehouses",
    table: {
      sku: "SKU",
      itemName: "Item Name",
      name: "Name",
      category: "Category",
      warehouse: "Warehouse",
      quantity: "Quantity",
      quantityOnHand: "Quantity on Hand",
      reorderPoint: "Reorder Point",
      unitCost: "Unit Cost",
      unitPrice: "Unit Price",
      totalValue: "Total Value",
      location: "Location",
      status: "Status",
    },
  },

  // Orders
  orders: {
    title: "Orders",
    description: "View and manage customer orders",
    loadFailed: "Failed to load orders: {message}",
    allOrders: "All Orders",
    totalOrders: "Total Orders",
    totalRevenue: "Total Revenue",
    avgOrderValue: "Avg Order Value",
    onTimeDelivery: "On-Time Delivery",
    itemsCount: "{count} items",
    quantity: "Qty",
    submittedOrders: "Submitted Restock Orders",
    noSubmittedOrders: "No restock orders have been submitted yet.",
    leadTime: "Lead Time (days)",
    submitted: "Submitted",
    total: "Total",
    table: {
      orderNumber: "Order Number",
      orderId: "Order ID",
      orderDate: "Order Date",
      date: "Date",
      customer: "Customer",
      category: "Category",
      warehouse: "Warehouse",
      items: "Items",
      value: "Value",
      totalValue: "Total Value",
      status: "Status",
      expectedDelivery: "Expected Delivery",
      actualDelivery: "Actual Delivery",
    },
  },

  // Restocking
  restocking: {
    title: "Restocking",
    description:
      "Plan purchases against a budget, prioritized by forecast demand",
    budget: "Budget",
    plannedSpend: "Planned Spend",
    remaining: "Remaining",
    budgetLabel: "Restocking budget",
    recommendations: "Recommended Purchases ({count})",
    placeOrder: "Place Order",
    placing: "Placing order...",
    noItems: "No items can be recommended within this budget.",
    orderPlaced: "Order {orderNumber} placed. Lead time: {days} days.",
    orderFailed: "Failed to place order",
    loadFailed: "Failed to load recommendations",
    table: {
      sku: "SKU",
      item: "Item",
      trend: "Trend",
      shortfall: "Forecast Shortfall",
      quantity: "Quantity",
      unitCost: "Unit Cost",
      lineTotal: "Line Total",
      supplier: "Supplier",
      leadTime: "Lead Time (days)",
    },
  },

  // Finance/Spending
  finance: {
    title: "Finance Dashboard",
    description: "Track revenue, costs, and financial performance",
    totalRevenue: "Total Revenue",
    totalCosts: "Total Costs",
    netProfit: "Net Profit",
    avgOrderValue: "Avg Order Value",
    fromOrders: "From {count} orders",
    costBreakdown: "Procurement + Operational + Labor + Overhead",
    margin: "margin",
    perOrderRevenue: "Per order revenue",
    revenueVsCosts: {
      title: "Monthly Revenue vs Costs",
      revenue: "Revenue",
      costs: "Total Costs",
    },
    monthlyCostFlow: {
      title: "Monthly Cost Flow",
      procurement: "Procurement",
      operational: "Operational",
      labor: "Labor",
      overhead: "Overhead",
    },
    categorySpending: {
      title: "Spending by Category",
      ofTotal: "of total",
    },
    transactions: {
      title: "Recent Transactions",
      id: "ID",
      description: "Description",
      vendor: "Vendor",
      date: "Date",
      amount: "Amount",
    },
  },

  // Demand Forecast
  demand: {
    title: "Demand Forecast",
    description: "Analyze demand trends and forecasts",
    loadFailed: "Failed to load demand forecasts: {message}",
    increasingDemand: "Increasing Demand",
    stableDemand: "Stable Demand",
    decreasingDemand: "Decreasing Demand",
    itemsCount: "{count} items",
    more: "more...",
    demandForecasts: "Demand Forecasts",
    table: {
      sku: "SKU",
      itemName: "Item Name",
      currentDemand: "Current Demand",
      forecastedDemand: "Forecasted Demand",
      change: "Change",
      trend: "Trend",
      period: "Period",
    },
  },

  // Filters
  filters: {
    timePeriod: "Time Period",
    location: "Location",
    category: "Category",
    orderStatus: "Order Status",
    all: "All",
    allMonths: "All Months",
  },

  // Statuses
  status: {
    delivered: "Delivered",
    shipped: "Shipped",
    processing: "Processing",
    backordered: "Backordered",
    submitted: "Submitted",
    inStock: "In Stock",
    lowStock: "Low Stock",
    adequate: "Adequate",
  },

  // Trends
  trends: {
    increasing: "increasing",
    stable: "stable",
    decreasing: "decreasing",
  },

  // Priority
  priority: {
    high: "High",
    medium: "Medium",
    low: "Low",
  },

  // Backlog view
  backlog: {
    title: "Backlog Management",
    subtitle: "Track and resolve inventory shortages",
    loading: "Loading backlog...",
    loadFailed: "Failed to load backlog: {message}",
    highPriority: "High Priority",
    mediumPriority: "Medium Priority",
    lowPriority: "Low Priority",
    totalItems: "Total Backlog Items",
    itemsTitle: "Backlog Items",
    noItems: "No backlog items - all orders can be fulfilled!",
    days: "{n} days",
  },

  // Categories
  categories: {
    circuitBoards: "Circuit Boards",
    sensors: "Sensors",
    actuators: "Actuators",
    controllers: "Controllers",
    powerSupplies: "Power Supplies",
  },

  // Spending Categories
  spendingCategories: {
    rawMaterials: "Raw Materials",
    components: "Components",
    equipment: "Equipment",
    consumables: "Consumables",
  },

  // Warehouses
  warehouses: {
    sanFrancisco: "San Francisco",
    london: "London",
    tokyo: "Tokyo",
  },

  // Months
  months: {
    jan: "Jan",
    feb: "Feb",
    mar: "Mar",
    apr: "Apr",
    may: "May",
    jun: "Jun",
    jul: "Jul",
    aug: "Aug",
    sep: "Sep",
    oct: "Oct",
    nov: "Nov",
    dec: "Dec",
    january: "January",
    february: "February",
    march: "March",
    april: "April",
    june: "June",
    july: "July",
    august: "August",
    september: "September",
    october: "October",
    november: "November",
    december: "December",
  },

  // Profile Menu
  profile: {
    profileDetails: "Profile Details",
    myTasks: "My Tasks",
    logout: "Logout",
  },

  // Profile Details Modal
  profileDetails: {
    title: "Profile Details",
    email: "Email",
    department: "Department",
    location: "Location",
    phone: "Phone",
    joinDate: "Join Date",
    employeeId: "Employee ID",
    close: "Close",
  },

  // Tasks Modal
  tasks: {
    title: "My Tasks",
    taskTitle: "Task Title",
    taskTitlePlaceholder: "Enter task title...",
    priority: "Priority",
    dueDate: "Due Date",
    addTask: "Add Task",
    noTasks: "No tasks yet. Add your first task above!",
  },

  // Language
  language: {
    english: "English",
    japanese: "Japanese",
    selectLanguage: "Select Language",
  },

  // Reports
  reports: {
    title: "Performance Reports",
    description: "View quarterly performance metrics and monthly trends",
    loading: "Loading reports...",
    loadError: "Failed to load reports: {message}",
    quarterlyPerformance: "Quarterly Performance",
    quarter: "Quarter",
    fulfillmentRate: "Fulfillment Rate",
    monthlyRevenueTrend: "Monthly Revenue Trend",
    momAnalysis: "Month-over-Month Analysis",
    month: "Month",
    revenue: "Revenue",
    change: "Change",
    growthRate: "Growth Rate",
    notAvailable: "N/A",
    monthLabel: "{month} {year}",
    totalRevenueYtd: "Total Revenue (YTD)",
    avgMonthlyRevenue: "Avg Monthly Revenue",
    totalOrdersYtd: "Total Orders (YTD)",
    bestQuarter: "Best Performing Quarter",
  },

  // Common
  common: {
    loading: "Loading...",
    error: "Error",
    noData: "No data available",
    viewDetails: "View Details",
    close: "Close",
    save: "Save",
    cancel: "Cancel",
    search: "Search",
    filter: "Filter",
    export: "Export",
    items: "items",
  },
};
