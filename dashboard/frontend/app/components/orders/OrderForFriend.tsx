"use client";

import { useMemo, useState } from "react";
import {
  ShoppingBag, Pizza, ShoppingBasket, Shirt, Footprints,
  UserPlus, Plus, ShieldCheck, Trash2, Package
} from "lucide-react";

type Friend = {
  name: string;
  phone: string;
  address: string;
};

type OrderItem = {
  id: number;
  category: string;
  name: string;
  price: number;
};

const categories = [
  { name: "Food", icon: Pizza },
  { name: "Groceries", icon: ShoppingBasket },
  { name: "Clothing", icon: Shirt },
  { name: "Shoes", icon: Footprints },
];

export default function OrderForFriend() {
  const [friend, setFriend] = useState<Friend>({
    name: "", phone: "", address: ""
  });
  const [savedFriend, setSavedFriend] = useState<Friend | null>(null);
  const [category, setCategory] = useState("Food");
  const [itemName, setItemName] = useState("");
  const [price, setPrice] = useState("");
  const [budget, setBudget] = useState("150");
  const [items, setItems] = useState<OrderItem[]>([]);
  const [approved, setApproved] = useState(false);
  const [message, setMessage] = useState("");

  const total = useMemo(
    () => items.reduce((sum, item) => sum + item.price, 0),
    [items]
  );

  function saveFriend() {
    if (!friend.name.trim() || !friend.address.trim()) {
      setMessage("Enter your friend's name and delivery address.");
      return;
    }
    setSavedFriend({ ...friend });
    setMessage("Friend profile saved for this session.");
  }

  function addItem() {
    const amount = Number(price);
    if (!itemName.trim() || !Number.isFinite(amount) || amount <= 0) {
      setMessage("Enter an item and a valid estimated price.");
      return;
    }
    setItems((current) => [
      ...current,
      { id: Date.now(), category, name: itemName.trim(), price: amount }
    ]);
    setItemName("");
    setPrice("");
    setApproved(false);
    setMessage("");
  }

  function removeItem(id: number) {
    setItems((current) => current.filter((item) => item.id !== id));
    setApproved(false);
  }

  const withinBudget = total <= Number(budget);

  return (
    <section className="panel dual-panel order-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">PERSONAL SHOPPING</p>
          <h2>Order for a Friend</h2>
        </div>
        <ShoppingBag />
      </div>

      <p className="muted small">
        Prepare food, groceries, clothing, and shoe orders for people you care about.
      </p>

      <div className="order-section">
        <h3><UserPlus size={16} /> Delivery recipient</h3>
        <div className="order-fields">
          <input
            placeholder="Friend's name"
            value={friend.name}
            onChange={(e) => setFriend({ ...friend, name: e.target.value })}
          />
          <input
            placeholder="Phone number"
            value={friend.phone}
            onChange={(e) => setFriend({ ...friend, phone: e.target.value })}
          />
          <textarea
            placeholder="Full delivery address"
            value={friend.address}
            onChange={(e) => setFriend({ ...friend, address: e.target.value })}
          />
          <button className="order-secondary" onClick={saveFriend}>
            Save recipient
          </button>
        </div>
        {savedFriend && (
          <p className="order-confirm">
            Recipient saved: {savedFriend.name}
          </p>
        )}
      </div>

      <div className="order-section">
        <h3><Package size={16} /> Shopping category</h3>
        <div className="order-categories">
          {categories.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={category === name ? "order-category selected" : "order-category"}
              onClick={() => setCategory(name)}
            >
              <Icon size={19} />
              <span>{name}</span>
            </button>
          ))}
        </div>

        <div className="order-fields">
          <input
            placeholder={`What ${category.toLowerCase()} does your friend need?`}
            value={itemName}
            onChange={(e) => setItemName(e.target.value)}
          />
          <input
            type="number"
            min="0.01"
            step="0.01"
            placeholder="Estimated price in dollars"
            value={price}
            onChange={(e) => setPrice(e.target.value)}
          />
          <button className="order-primary" onClick={addItem}>
            <Plus size={16} /> Add item
          </button>
        </div>
      </div>

      <div className="order-section">
        <h3>Order summary</h3>
        {items.length === 0 ? (
          <p className="muted small">Your shopping list is empty.</p>
        ) : (
          <div className="order-items">
            {items.map((item) => (
              <div className="order-item" key={item.id}>
                <div>
                  <strong>{item.name}</strong>
                  <small>{item.category}</small>
                </div>
                <strong>${item.price.toFixed(2)}</strong>
                <button
                  className="order-remove"
                  onClick={() => removeItem(item.id)}
                  aria-label={`Remove ${item.name}`}
                >
                  <Trash2 size={15} />
                </button>
              </div>
            ))}
          </div>
        )}

        <label className="order-budget">
          Spending limit ($)
          <input
            type="number"
            min="0"
            value={budget}
            onChange={(e) => {
              setBudget(e.target.value);
              setApproved(false);
            }}
          />
        </label>

        <div className="order-total">
          <span>Estimated subtotal</span>
          <strong>${total.toFixed(2)}</strong>
        </div>
        {!withinBudget && (
          <p className="order-warning">Your order exceeds the spending limit.</p>
        )}
        <p className="muted small">
          Taxes, delivery fees, tips, and final retailer prices are not included.
        </p>
      </div>

      <div className="order-approval">
        <ShieldCheck size={21} />
        <div>
          <strong>Founder approval required</strong>
          <p className="muted small">
            No order can be purchased or paid for automatically.
          </p>
        </div>
      </div>

      <button
        className="order-primary order-approve"
        disabled={!savedFriend || items.length === 0 || !withinBudget || approved}
        onClick={() => {
          setApproved(true);
          setMessage("Order draft approved for the next integration stage. No purchase was made.");
        }}
      >
        {approved ? "Draft approved" : "Approve order draft"}
      </button>

      {message && <p className="order-message">{message}</p>}
      <p className="order-disclaimer">
        Prototype mode · No retailer checkout or payment is connected yet.
      </p>
    </section>
  );
}
